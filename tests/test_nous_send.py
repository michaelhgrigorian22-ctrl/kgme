import json
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

from kgme import nous_send

MODEL = "deepseek/deepseek-v9"
TEXT = "the handoff and the patch \u2028 with -t terminal in it\n"
REPLY = "## Findings\n| (none) |\n## Verdict\nPASS\n"
SESSION = "20261225_140000_ab12cd"
STUB = """#!{python}
import json, os, pathlib, subprocess, sys, time
argv = sys.argv[1:]
query = pathlib.Path(argv[argv.index("--query-file") + 1])
seen = {{
    "argv": argv, "cwd": os.getcwd(), "query": str(query),
    "text": query.read_bytes().decode("utf-8"), "files": sorted(os.listdir(".")),
    "marked": sorted(k for k in os.environ if k.startswith(("CLAUDE", "KGME_LOOP"))),
}}
pathlib.Path({seen!r}).write_text(json.dumps(seen))
if {child!r}:
    grandchild = subprocess.Popen(["sleep", "30"])
    pathlib.Path({seen!r} + ".pid").write_text(str(grandchild.pid))
time.sleep({sleep!r})
sys.stderr.write({err!r})
sys.stdout.buffer.write(pathlib.Path({stream!r}).read_bytes())
sys.exit({code!r})
"""
SAID = f"Session: {SESSION}"
CLOSED = f"session_id: {SESSION}"


def system(**more: object) -> str:
    return json.dumps({"type": "system", "subtype": "init", "model": MODEL} | more)


def words(text: str = REPLY) -> str:
    return json.dumps({"type": "text", "text": text}, ensure_ascii=False)


def result(**more: object) -> str:
    base = {
        "type": "result", "session_id": SESSION, "exit_code": 0, "text": REPLY,
        "tokens": {"total": 10}, "duration_ms": 900,
    }  # fmt: skip
    return json.dumps(base | more, ensure_ascii=False)


def stream(*lines: str) -> str:
    return "\n".join(lines) + "\n"


CLEAN = stream(system(), SAID, words(), result(), "", CLOSED)


class Stub:
    def __init__(self, tmp_path: Path) -> None:
        self.bin = tmp_path / "bin"
        self.seen_path = tmp_path / "seen.json"
        self.stream_path = tmp_path / "stream.jsonl"
        self.temp = tmp_path / "temp"
        self.bin.mkdir()
        self.temp.mkdir()
        self.write(CLEAN)

    def write(
        self, out: str, code: int = 0, sleep: float = 0, err: str = "", child: bool = False
    ) -> None:
        self.stream_path.write_text(out, encoding="utf-8")
        script = self.bin / "hermes"
        script.write_text(
            STUB.format(
                python=sys.executable, seen=str(self.seen_path), stream=str(self.stream_path),
                code=code, sleep=sleep, err=err, child=child,
            )
        )  # fmt: skip
        script.chmod(0o755)

    def seen(self) -> dict:
        return json.loads(self.seen_path.read_text())

    def left(self) -> list[str]:
        return os.listdir(self.temp)

    def grandchild(self) -> int:
        return int(Path(f"{self.seen_path}.pid").read_text())


def is_gone(pid: int, seconds: float = 10) -> bool:
    ends = time.monotonic() + seconds
    while time.monotonic() < ends:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def stub(tmp_path: Path, monkeypatch) -> Stub:
    made = Stub(tmp_path)
    monkeypatch.setenv("PATH", f"{made.bin}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(tempfile, "tempdir", str(made.temp))
    monkeypatch.setattr(nous_send.config, "read_config", lambda *a, **k: {})
    return made


def flag(argv: list[str], name: str) -> str:
    assert argv.count(name) == 1
    return argv[argv.index(name) + 1]


@pytest.mark.blocking
def test_send_runs_the_one_command_and_returns_the_reply(stub: Stub) -> None:
    assert nous_send.send(MODEL, TEXT) == REPLY
    seen = stub.seen()
    assert seen["argv"] == [
        "-p", "kgme-conductor", "chat", "--oneshot", "--safe-mode", "--format", "stream-json",
        "--max-turns", "1", "--source", "tool", "--provider", "nous", "-m", MODEL, "-t", "",
        "--query-file", seen["query"],
    ]  # fmt: skip
    assert seen["text"] == TEXT
    assert seen["files"] == [Path(seen["query"]).name]
    assert Path(seen["cwd"]).resolve() == Path(seen["query"]).parent.resolve()
    assert Path(seen["cwd"]).resolve().parent == stub.temp.resolve()
    assert stub.left() == []


@pytest.mark.blocking
@pytest.mark.parametrize("model", ["glm-9", "z-ai/glm-9:free", "Hermes-5-405B"])
@pytest.mark.parametrize("profile", ["kgme-conductor", "other"])
def test_the_arguments_always_hold_the_empty_toolset_and_safe_mode(
    model: str, profile: str
) -> None:
    argv = nous_send.build_argv(profile, model, Path("/x/query.md"))
    assert flag(argv, "-t") == ""
    assert argv.count("--safe-mode") == 1
    assert flag(argv, "--max-turns") == "1"
    assert flag(argv, "-m") == model and flag(argv, "-p") == profile


@pytest.mark.blocking
@pytest.mark.parametrize("name", ["", "-t", "--toolsets=terminal", "a b", "a\n", " a", None])
def test_a_name_that_could_be_an_option_is_refused_before_any_run(stub: Stub, name) -> None:
    with pytest.raises(ValueError):
        nous_send.send(name, TEXT)
    with pytest.raises(ValueError):
        nous_send.build_argv(name, MODEL, Path("/x/query.md"))
    assert not stub.seen_path.exists() and stub.left() == []


@pytest.mark.blocking
def test_the_profile_comes_from_the_configuration(stub: Stub, monkeypatch) -> None:
    settings = {"providers": {"nous_profile": "kgme-reviewer"}}
    monkeypatch.setattr(nous_send.config, "read_config", lambda *a, **k: settings)
    nous_send.send(MODEL, TEXT)
    assert flag(stub.seen()["argv"], "-p") == "kgme-reviewer"


@pytest.mark.blocking
def test_the_session_variables_of_this_run_do_not_reach_hermes(stub: Stub, monkeypatch) -> None:
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("KGME_LOOP_OUTPUTS", "x")
    nous_send.send(MODEL, TEXT)
    assert stub.seen()["marked"] == []


@pytest.mark.blocking
def test_a_long_reply_in_several_text_lines_is_whole() -> None:
    parts = [words(REPLY[:12]), words(REPLY[12:20]), words(REPLY[20:])]
    lines = [system(), SAID, *parts, result(), "", CLOSED]
    assert nous_send.parse_stream(stream(*lines), MODEL) == REPLY


@pytest.mark.blocking
def test_a_unicode_line_separator_inside_a_reply_is_not_a_line_end() -> None:
    odd = REPLY + "one\u2028two\n"
    lines = [system(), SAID, words(odd), result(text=odd), "", CLOSED]
    assert nous_send.parse_stream(stream(*lines), MODEL) == odd


BAD = {
    "a tool line": [system(), SAID, '{"type": "tool", "name": "terminal"}', words(), result()],
    "a tool_use line": [system(), words(), '{"type": "tool_use"}', result()],
    "a line with no type": [system(), words(), "{}", result()],
    "a list line": [system(), words(), "[]", result()],
    "a plain line": [system(), "Running terminal", words(), result()],
    "a session line with more": [system(), SAID + " and more", words(), result()],
    "two session lines": [system(), SAID, SAID, words(), result()],
    "a different model": [system(model="other"), words(), result()],
    "a system line of another subtype": [system(subtype="tools"), words(), result()],
    "no system line": [words(), result()],
    "two system lines": [system(), system(), words(), result()],
    "a late system line": [words(), system(), result()],
    "two results": [system(), words(), result(), result()],
    "no result": [system(), words()],
    "text after the result": [system(), words(), result(), words()],
    "a non-zero exit": [system(), words(), result(exit_code=1)],
    "an exit of false": [system(), words(), result(exit_code=False)],
    "an exit of text": [system(), words(), result(exit_code="0")],
    "an empty result": [system(), words(" "), result(text=" ")],
    "a result without text": [system(), words(), result(text=None)],
    "a text line without text": [system(), words(), '{"type": "text"}', result()],
    "a result that differs from the text": [system(), words("BLOCK"), result()],
    "nothing": [],
}


@pytest.mark.blocking
@pytest.mark.parametrize("lines", BAD.values(), ids=BAD.keys())
def test_a_stream_that_is_not_clean_is_refused(stub: Stub, lines: list[str]) -> None:
    stub.write(stream(*lines))
    with pytest.raises(ValueError):
        nous_send.send(MODEL, TEXT)
    assert stub.left() == []


@pytest.mark.blocking
def test_a_refusal_never_quotes_the_stream(stub: Stub) -> None:
    stub.write(stream(system(), "SENTINEL", words(), result()))
    with pytest.raises(ValueError) as caught:
        nous_send.send(MODEL, TEXT)
    assert "SENTINEL" not in str(caught.value)


@pytest.mark.blocking
def test_a_failed_process_is_refused_whatever_it_printed(stub: Stub) -> None:
    stub.write(CLEAN, code=3, err="SENTINEL")
    with pytest.raises(RuntimeError) as caught:
        nous_send.send(MODEL, TEXT)
    assert "3" in str(caught.value) and "SENTINEL" not in str(caught.value)
    assert stub.left() == []


@pytest.mark.transient
def test_a_rate_limit_is_named_so_the_ledger_can_class_it(stub: Stub) -> None:
    stub.write("", code=1, err="HTTP 429 for SENTINEL")
    with pytest.raises(RuntimeError) as caught:
        nous_send.send(MODEL, TEXT)
    assert nous_send.events.classify_failure(str(caught.value)) == "transient"
    assert "SENTINEL" not in str(caught.value)


@pytest.mark.blocking
def test_a_timeout_ends_the_children_and_leaves_no_folder(stub: Stub, monkeypatch) -> None:
    settings = {"providers": {"nous_timeout_seconds": 3}}
    monkeypatch.setattr(nous_send.config, "read_config", lambda *a, **k: settings)
    stub.write(CLEAN, sleep=30, child=True)
    started = time.monotonic()
    with pytest.raises(TimeoutError, match="3 seconds"):
        nous_send.send(MODEL, TEXT)
    assert time.monotonic() - started < 20
    assert is_gone(stub.grandchild())
    assert stub.left() == []


@pytest.mark.blocking
def test_a_missing_hermes_leaves_no_folder(stub: Stub, monkeypatch) -> None:
    monkeypatch.setenv("PATH", str(stub.temp))
    with pytest.raises(FileNotFoundError):
        nous_send.send(MODEL, TEXT)
    assert stub.left() == []


@pytest.mark.blocking
def test_a_folder_inside_a_repository_is_refused(stub: Stub) -> None:
    (stub.temp.parent / ".git").write_text("gitdir: elsewhere\n")
    with pytest.raises(ValueError, match="repository"):
        nous_send.send(MODEL, TEXT)
    assert not stub.seen_path.exists() and stub.left() == []


@pytest.mark.blocking
def test_the_time_limit_without_the_key_is_todays(stub: Stub, monkeypatch) -> None:
    given: list[int] = []
    real = nous_send.run_hermes

    def run(argv: list[str], folder: Path, seconds: int) -> str:
        given.append(seconds)
        return real(argv, folder, seconds)

    monkeypatch.setattr(nous_send, "run_hermes", run)
    nous_send.send(MODEL, TEXT)
    settings = {"providers": {"nous_timeout_seconds": 90}}
    monkeypatch.setattr(nous_send.config, "read_config", lambda *a, **k: settings)
    nous_send.send(MODEL, TEXT)
    assert given == [600, 90]


@pytest.mark.blocking
@pytest.mark.parametrize("value", [0, -5, True, 1.5, "600", None, []])
def test_a_time_limit_that_is_no_count_of_seconds_sends_nothing(
    stub: Stub, monkeypatch, value: object
) -> None:
    settings = {"providers": {"nous_timeout_seconds": value}}
    monkeypatch.setattr(nous_send.config, "read_config", lambda *a, **k: settings)
    with pytest.raises(ValueError, match="nous_timeout_seconds"):
        nous_send.send(MODEL, TEXT)
    assert not stub.seen_path.exists() and stub.left() == []


@pytest.mark.advisory
def test_the_tokens_come_from_the_result_line(stub: Stub) -> None:
    assert nous_send.send_counted(MODEL, TEXT) == (REPLY, 10)
    for tokens in (None, 5, {}, {"total": "10"}, {"total": True}, {"total": -1}):
        stub.write(stream(system(), words(), result(tokens=tokens)))
        assert nous_send.send_counted(MODEL, TEXT) == (REPLY, None)


@pytest.mark.blocking
def test_nothing_is_printed(stub: Stub, capfd) -> None:
    nous_send.send(MODEL, TEXT)
    assert capfd.readouterr() == ("", "")
