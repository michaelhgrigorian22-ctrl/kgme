import hashlib
import json
import random
import sqlite3
from pathlib import Path

import pytest

from kgme import cli, ledger, picker, picker_io

SETTINGS = {
    "paths": {
        "ledger_dir": "rec/ledger",
        "trace_dir": "rec/trace",
        "scratch_dir": "rec/scratch",
    },
    "hooks": {"read_only_tools": ["Read"]},
}
KEPT = "/work/kgme"
OTHER = "/work/secret"


def make_db(path: Path) -> Path:
    con = sqlite3.connect(path)
    con.execute("create table sessions (id text, source text, cwd text)")
    con.execute(
        "create table messages (id integer primary key, session_id text, role text, "
        "content text, tool_calls text, _compressed_summary integer, display_kind text)"
    )
    con.executemany(
        "insert into sessions values (?, ?, ?)",
        [
            ("s1", "local", KEPT),
            ("s2", "telegram", KEPT),
            ("s3", "gui", OTHER),
            ("s4", "cron", KEPT),
        ],
    )
    rows = [
        ("s1", "user", "what is a ULID", None, 0, None),
        ("s1", "assistant", "a sortable id", None, 0, None),
        ("s1", "user", "list my files", None, 0, None),
        ("s1", "assistant", "", '[{"name": "ls"}]', 0, None),
        ("s1", "tool", "a b c", None, 0, None),
        ("s1", "assistant", "a, b and c", None, 0, None),
        ("s1", "user", "summary text", None, 1, None),
        ("s1", "user", "a note", None, 0, "note"),
        ("s1", "user", "explain WAL mode", None, 0, None),
        ("s1", "assistant", "write-ahead log", "[]", 0, None),
        ("s2", "user", "what is a ULID", None, 0, None),
        ("s2", "assistant", "an id", None, 0, None),
        ("s3", "user", "my bank balance", None, 0, None),
        ("s3", "assistant", "private", None, 0, None),
        ("s4", "user", "cron prompt", None, 0, None),
        ("s4", "assistant", "cron reply", None, 0, None),
    ]
    con.executemany(
        "insert into messages (session_id, role, content, tool_calls, _compressed_summary, "
        "display_kind) values (?, ?, ?, ?, ?, ?)",
        rows,
    )
    con.commit()
    con.close()
    return path


class Stub:
    def __init__(self, verdict: str = "pass") -> None:
        self.calls: list[tuple[str, str, str]] = []
        self.verdict = verdict

    def __call__(self, model: str, system: str, prompt: str) -> str:
        self.calls.append((model, system, prompt))
        if system == picker.GRADER_SYSTEM:
            return json.dumps({"verdict": self.verdict, "reason": "fine"})
        return "an answer"


def replay(tmp_path: Path, db: Path, stub, *extra: str) -> int:
    args = picker.build_parser().parse_args(["replay", "--db", str(db), "--cwd", KEPT, *extra])
    return picker_io.run_replay(tmp_path, SETTINGS, args, stub)


def all_events(tmp_path: Path) -> list[dict]:
    dirs = ledger.Dirs(tmp_path / "rec" / "ledger", tmp_path / "rec" / "trace", ("Read",))
    return ledger.read(dirs=dirs)


@pytest.mark.blocking
def test_selection_leaves_out_tools_duplicates_and_unnamed_folders(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    turns, counts = picker_io.read_turns([db], [KEPT], 4000)
    assert [t["prompt"] for t in turns] == ["what is a ULID", "explain WAL mode"]
    assert all(t["cwd"] == KEPT for t in turns)
    assert counts[KEPT]["kept"] == 2
    assert counts[KEPT]["tool"] == 1
    assert counts[KEPT]["duplicate"] == 1
    assert OTHER not in counts
    assert "a sortable id" in turns[1]["context"]


@pytest.mark.blocking
def test_context_is_cut_to_the_fixed_size(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    turns, _ = picker_io.read_turns([db], [KEPT], 10)
    assert turns and all(len(t["context"]) <= 10 for t in turns)


@pytest.mark.blocking
def test_the_database_is_unchanged_after_a_run(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    replay(tmp_path, db, Stub())
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


@pytest.mark.blocking
def test_two_calls_per_prompt_none_on_a_rerun(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    stub = Stub()
    assert replay(tmp_path, db, stub) == 0
    assert len(stub.calls) == 4
    answers = [c for c in stub.calls if c[1] != picker.GRADER_SYSTEM]
    grades = [c for c in stub.calls if c[1] == picker.GRADER_SYSTEM]
    assert {c[0] for c in answers} == {picker.ANSWER_MODEL}
    assert {c[0] for c in grades} == {picker.GRADER_MODEL}
    assert all("write-ahead log" not in c[2] for c in grades)
    rerun = Stub()
    assert replay(tmp_path, db, rerun) == 0
    assert rerun.calls == []
    rows = picker_io.read_rows(tmp_path, SETTINGS)
    assert len(rows) == 2 and {r["verdict"] for r in rows} == {"pass"}


@pytest.mark.blocking
def test_models_and_limit_follow_the_flags(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    stub = Stub()
    replay(tmp_path, db, stub, "--limit", "1", "--model", "m-a", "--grader", "m-g")
    assert [c[0] for c in stub.calls] == ["m-a", "m-g"]


@pytest.mark.blocking
def test_a_dry_run_calls_no_model(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    db = make_db(tmp_path / "h.db")
    stub = Stub()
    assert replay(tmp_path, db, stub, "--dry-run") == 0
    assert stub.calls == []
    out = capsys.readouterr().out
    assert KEPT in out and "kept 2" in out
    assert picker_io.read_rows(tmp_path, SETTINGS) == []


@pytest.mark.blocking
def test_no_prompt_text_in_any_ledger_event(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    replay(tmp_path, db, Stub())
    found = all_events(tmp_path)
    assert found
    text = json.dumps(found)
    for prompt in ("ULID", "WAL", "an answer", "fine", "sortable", KEPT):
        assert prompt not in text
    assert picker.ANSWER_MODEL in text and picker.GRADER_MODEL in text


@pytest.mark.blocking
def test_a_failed_call_leaves_the_row_for_a_rerun(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")

    def broken(model: str, system: str, prompt: str) -> str:
        return ""

    assert replay(tmp_path, db, broken) == 1
    assert picker_io.read_rows(tmp_path, SETTINGS) == []
    stub = Stub()
    replay(tmp_path, db, stub)
    assert len(stub.calls) == 4


@pytest.mark.blocking
def test_two_failed_prompts_first_stop_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = make_db(tmp_path / "h.db")
    turns = [
        {"key": f"k{i}", "session": "s", "source": "local", "cwd": KEPT, "position": i,
         "prompt": f"p{i}", "context": ""}
        for i in range(5)
    ]  # fmt: skip
    monkeypatch.setattr(picker_io, "read_turns", lambda *_: (turns, {}))
    seen = []

    def broken(model: str, system: str, prompt: str) -> str:
        seen.append(model)
        return ""

    assert replay(tmp_path, db, broken) == 1
    assert len(seen) == 2


@pytest.mark.blocking
def test_a_named_folder_with_no_rows_still_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    db = make_db(tmp_path / "h.db")
    replay(tmp_path, db, Stub(), "--cwd", "/work/typo", "--dry-run")
    assert "/work/typo: user 0" in capsys.readouterr().out


@pytest.mark.blocking
def test_the_limit_counts_only_unfinished_prompts(tmp_path: Path) -> None:
    db = make_db(tmp_path / "h.db")
    replay(tmp_path, db, Stub(), "--limit", "1")
    stub = Stub()
    replay(tmp_path, db, stub, "--limit", "1")
    assert len(stub.calls) == 2
    assert len(picker_io.read_rows(tmp_path, SETTINGS)) == 2


@pytest.mark.blocking
def test_run_claude_uses_an_empty_folder_a_clean_env_and_stdin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = {}

    class Done:
        returncode = 0
        stdout = '{"result": "ok"}'
        stderr = ""

    def fake_run(argv: list[str], **kw) -> Done:
        seen.update(kw, argv=argv, listing=list(Path(kw["cwd"]).iterdir()))
        return Done()

    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/x")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.setattr(picker_io.subprocess, "run", fake_run)
    assert picker_io.run_claude("m-x", "SYS", "the prompt") == "ok"
    assert seen["input"] == "the prompt"
    assert seen["listing"] == []
    assert not any(k.startswith("CLAUDE") for k in seen["env"])
    assert "ANTHROPIC_API_KEY" not in seen["env"]
    assert seen["argv"] == picker.call_argv("m-x", "SYS")


@pytest.mark.blocking
def test_run_claude_reports_a_failed_call(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    class Done:
        returncode = 1
        stdout = ""
        stderr = "model not found\nmore"

    monkeypatch.setattr(picker_io.subprocess, "run", lambda *a, **k: Done())
    assert picker_io.run_claude("m-x", "SYS", "p") == ""
    assert "exited 1: model not found" in capsys.readouterr().err


@pytest.mark.blocking
def test_verdict_parsing() -> None:
    assert picker.parse_verdict('{"verdict": "fail", "reason": "uses {x}"}') == (
        "fail",
        "uses {x}",
    )
    assert picker.parse_verdict('x {"verdict": "pass", "reason": "ok"}') == ("pass", "ok")
    assert picker.parse_verdict('{"verdict": "FAIL", "reason": "no"}') == ("fail", "no")
    assert picker.parse_verdict("maybe") is None
    assert picker.parse_verdict('{"verdict": "pass"}') is None


@pytest.mark.blocking
def test_call_argv_loads_no_tools_and_takes_the_prompt_on_stdin() -> None:
    argv = picker.call_argv("m-x", "SYS")
    assert argv[:2] == ["claude", "-p"]
    for flag in ("--safe-mode", "--strict-mcp-config", "--no-session-persistence"):
        assert flag in argv
    assert argv[argv.index("--max-turns") + 1] == "1"
    assert argv[argv.index("--model") + 1] == "m-x"
    assert argv[argv.index("--system-prompt") + 1] == "SYS"
    assert argv[-2:] == ["--tools", ""]


@pytest.mark.blocking
def test_reply_text_reads_the_json_result() -> None:
    assert picker.reply_text('{"result": "hi", "is_error": false}') == "hi"
    assert picker.reply_text('{"result": "hi", "is_error": true}') == ""
    assert picker.reply_text("not json") == ""


@pytest.mark.blocking
def test_label_hides_the_grade_and_records_the_answer(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    db = make_db(tmp_path / "h.db")
    replay(tmp_path, db, Stub(verdict="fail"))
    capsys.readouterr()
    answers = iter(["p", "x", "f"])
    args = picker.build_parser().parse_args(["label"])
    assert picker_io.run_label(tmp_path, SETTINGS, args, lambda _: next(answers)) == 0
    out = capsys.readouterr().out
    assert "an answer" in out and "fine" not in out
    labels = picker_io.read_labels(tmp_path, SETTINGS)
    assert sorted(labels.values()) == ["fail", "pass"]
    again = picker_io.run_label(tmp_path, SETTINGS, args, lambda _: pytest.fail("asked"))
    assert again == 0


def fit_rows(seed: int, separable: bool) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(80):
        good = i % 2 == 0
        word = "define" if good else "refactor"
        verdict = ("pass" if good else "fail") if separable else rng.choice(["pass", "fail"])
        rows.append(
            {
                "key": f"k{i}",
                "session": f"s{i % 8}",
                "prompt": f"{word} thing {i}",
                "context": "c" * rng.randint(0, 50),
                "position": rng.randint(0, 9),
                "verdict": verdict,
            }
        )
    return rows


@pytest.mark.blocking
def test_fit_separates_a_separable_fixture() -> None:
    result = picker.fit(fit_rows(1, True), {})
    assert result["auc"] > 0.9
    assert result["cheap_share"] >= 0.4


@pytest.mark.blocking
def test_fit_reports_no_gain_on_random_labels() -> None:
    result = picker.fit(fit_rows(2, False), {})
    assert abs(result["auc"] - 0.5) < 0.2
    assert result["cheap_share"] == 0.0


@pytest.mark.blocking
def test_fit_counts_agreement_with_labels() -> None:
    rows = fit_rows(1, True)
    labels = {"k0": "pass", "k1": "pass", "k2": "pass"}
    result = picker.fit(rows, labels)
    assert result["agree"] == 2 and result["labelled"] == 3


@pytest.mark.blocking
def test_wilson_interval_brackets_the_rate() -> None:
    low, high = picker.wilson(45, 50)
    assert low < 0.9 < high
    assert picker.wilson(0, 0) == (0.0, 1.0)


@pytest.mark.blocking
def test_fit_command_prints_and_records_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    db = make_db(tmp_path / "h.db")
    replay(tmp_path, db, Stub())
    args = picker.build_parser().parse_args(["fit"])
    assert picker_io.run_fit(tmp_path, SETTINGS, args) == 0
    assert "pass rate" in capsys.readouterr().out
    assert any(e["key"] == "picker:fit" for e in all_events(tmp_path))


@pytest.mark.blocking
def test_cli_dispatches_picker(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    def fake(argv: list[str]) -> int:
        seen["argv"] = argv
        return 7

    monkeypatch.setattr(cli, "run_picker", fake)
    assert cli.main(["picker", "fit"]) == 7
    assert seen["argv"] == ["fit"]
