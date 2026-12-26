import argparse
import dataclasses
import json
from pathlib import Path

import pytest

from kgme import cli, config, crew, crew_io, nous_review, review, review_io, review_run
from kgme.checks import before_review, patch, patch_io, plan_warnings, unsafe_calls
from tests import test_land as toy
from tests import test_land_two as two

pytestmark = pytest.mark.blocking

fx = toy.fx
UNIT = toy.UNIT
CODE = "kgme/tool.py"
CLEAN = "VALUE = 1\n"
SHELL = "import subprocess\n\n\ndef go(argv):\n    subprocess.run(argv, shell=True, timeout=9)\n"
FOUND = f"{CODE}:5: unsafe-call: go: runs a shell"
ROUTES = ("claude-fable-5-2", "gpt-6-astra", "nous:z-ai/glm-5.3")


def staged(fx: toy.Fixture, files: dict[str, str]) -> str:
    for rel, text in files.items():
        toy.write(fx.tree, rel, text)
        toy.git(fx.tree, "add", "--", rel)
    return review_io.read_staged_patch(fx.tree)


def committed(fx: toy.Fixture, files: dict[str, str]) -> None:
    staged(fx, files)
    toy.git(fx.tree, "commit", "--quiet", "-m", "before")


def written(fx: toy.Fixture) -> list[str]:
    roots = (fx.main / "logs", fx.main / "docs" / "audit")
    return sorted(p.as_posix() for root in roots for p in root.rglob("*") if p.is_file())


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    models: list[str] = []

    def reviewer(prompt: str, model: str, root: Path, out: Path, stream: Path):
        models.append(model)
        review_io.write_text(stream, two.reply())
        return 0, two.reply(), ""

    def attempt(model: str, *rest: object) -> tuple[int, str, str]:
        models.append(model)
        return 0, two.reply(), ""

    settings = {"models": {"reviewer": "gpt-6-astra", "arbiter": "a", "nous_reviewers": []}}
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_io, "run_reviewer", reviewer)
    monkeypatch.setattr(nous_review, "read_text_to_send", lambda *a, **k: "text")
    monkeypatch.setattr(nous_review, "run_attempt", attempt)
    monkeypatch.setattr(review, "second_refusal", lambda *a: "")
    return models


def cycle(fx: toy.Fixture, model: str, diff: str, second: bool = False, dry: bool = False) -> int:
    places = two.places_for(fx)
    return review_run.run_cycle(UNIT, model, "", diff, places, dry, backoff=(), second=second)


@pytest.mark.parametrize("second", [False, True])
@pytest.mark.parametrize("model", ROUTES)
def test_a_finding_starts_no_reviewer_on_any_route(
    fx: toy.Fixture, capsys, started: list[str], model: str, second: bool
) -> None:
    diff = staged(fx, {CODE: SHELL})
    before = written(fx)
    assert cycle(fx, model, diff, second) == before_review.REFUSED
    assert FOUND in capsys.readouterr().out
    assert started == [] and written(fx) == before


@pytest.mark.parametrize("second", [False, True])
@pytest.mark.parametrize("model", ROUTES)
def test_a_clean_diff_starts_the_reviewer_on_every_route(
    fx: toy.Fixture, started: list[str], model: str, second: bool
) -> None:
    cycle(fx, model, staged(fx, {CODE: CLEAN}), second)
    assert started == [review.nous_model(model) if model.startswith("nous:") else model]


@pytest.mark.parametrize("name", [name for name, _ in before_review.CHECKS])
def test_a_check_that_raises_refuses_and_names_itself(
    fx: toy.Fixture, capsys, started: list[str], monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    def broken(changes: object) -> list:
        raise RecursionError("too deep")

    planted = tuple((n, broken if n == name else c) for n, c in before_review.CHECKS)
    monkeypatch.setattr(before_review, "CHECKS", planted)
    diff = staged(fx, {CODE: CLEAN})
    before = written(fx)
    assert cycle(fx, ROUTES[0], diff) == before_review.REFUSED
    assert f"{name} could not run: RecursionError: too deep" in capsys.readouterr().out
    assert started == [] and written(fx) == before


def test_a_diff_the_checks_cannot_read_is_refused(
    fx: toy.Fixture, capsys, started: list[str]
) -> None:
    head = f"diff --git a/{CODE} b/{CODE}\n"
    gone = f"{head}index 1234567890..2345678901 100644\n@@ -1 +1 @@\n-a\n+b\n"
    for diff in (gone, head + "@@ -1 +1 @@\n-a\n+b\n", "--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n"):
        assert cycle(fx, ROUTES[0], diff) == before_review.REFUSED
        assert "the diff could not be read" in capsys.readouterr().out
    assert started == []


def test_the_checks_are_the_five_of_the_handoff() -> None:
    assert [name for name, _ in before_review.CHECKS] == [
        "unsafe-call", "live-state", "outcome-intent", "no-comment", "situation",
    ]  # fmt: skip


LIVE = (
    "from pathlib import Path\n\n\ndef test_it():\n"
    "    assert Path('docs/readers/review-loop.md').read_text()\n"
)
NO_INTENT = "from kgme import events\n\nevents.make_event(kind='outcome', ref=None)\n"


@pytest.mark.parametrize(
    "rel, text, line",
    [
        (CODE, SHELL, FOUND),
        ("tests/test_toy.py", LIVE, "tests/test_toy.py:5: live-state: test_it: "),
        (CODE, NO_INTENT, f"{CODE}:3: outcome-intent: <module>: "),
    ],
)
def test_three_checks_refuse(
    fx: toy.Fixture, capsys, started: list[str], rel: str, text: str, line: str
) -> None:
    assert cycle(fx, ROUTES[0], staged(fx, {rel: text})) == before_review.REFUSED
    assert f"\n{line}" in f"\n{capsys.readouterr().out}" and started == []


@pytest.mark.parametrize(
    "text, line",
    [
        ("VALUE = 1  # why\n", f"advisory: {CODE}:1: no-comment: <module>: a comment"),
        ("import json\n\nA = json.loads('1')\n", f"advisory: {CODE}:3: situation: <module>: "),
    ],
)
def test_the_two_checks_with_false_alarms_warn_and_the_reviewer_starts(
    fx: toy.Fixture, capsys, started: list[str], text: str, line: str
) -> None:
    assert cycle(fx, ROUTES[0], staged(fx, {CODE: text})) == 0
    assert line in capsys.readouterr().out and started == [ROUTES[0]]


def test_a_moved_docstring_warns_and_the_reviewer_starts(
    fx: toy.Fixture, capsys, started: list[str]
) -> None:
    doc = '"""Why it is so."""\n'
    committed(fx, {CODE: doc + CLEAN})
    assert cycle(fx, ROUTES[0], staged(fx, {CODE: CLEAN, "kgme/other.py": doc})) == 0
    said = capsys.readouterr().out
    assert "advisory: kgme/other.py:1: no-comment: <module>: a docstring, moved" in said
    assert started == [ROUTES[0]]


EXAMPLE = (
    f"# Plan: {toy.HANDOFF}\n\n```\n--- a/{CODE}\n+++ b/{CODE}\n@@ -1 +1 @@\n-a\n+b\n"
    f"diff --git a/{CODE} b/{CODE}\n@@ -1 +1 @@\n```\n"
)


@pytest.mark.parametrize("model", ROUTES)
def test_a_plan_that_shows_a_diff_reaches_the_reviewer(
    fx: toy.Fixture, capsys, started: list[str], model: str
) -> None:
    places = two.places_for(fx)
    unit = f"{toy.HANDOFF}:plan"
    code = review_run.run_cycle(unit, model, "", EXAMPLE, places, False, backoff=(), is_plan=True)
    assert code != before_review.REFUSED and len(started) == 1
    assert "could not be read" not in capsys.readouterr().out


@pytest.mark.parametrize("unit", [UNIT, f"{toy.HANDOFF}:plan"])
def test_a_diff_is_checked_whatever_its_unit_or_its_text_looks_like(
    fx: toy.Fixture, capsys, started: list[str], unit: str
) -> None:
    places = two.places_for(fx)
    diff = staged(fx, {CODE: SHELL})
    for text in (diff, f"# Plan: {toy.HANDOFF}\n\n## Task: a\n{diff}", EXAMPLE):
        code = review_run.run_cycle(unit, ROUTES[0], "", text, places, False, backoff=())
        assert code == before_review.REFUSED
    assert FOUND in capsys.readouterr().out and started == []


def test_an_old_finding_on_a_line_the_diff_leaves_alone_is_not_refused(
    fx: toy.Fixture, capsys, started: list[str]
) -> None:
    old = '"""Old."""\n# old\n' + SHELL
    committed(fx, {CODE: old})
    assert cycle(fx, ROUTES[0], staged(fx, {CODE: old + "\n\nVALUE = 1\n"})) == 0
    assert started == [ROUTES[0]]
    assert "unsafe-call" not in capsys.readouterr().out


def test_a_call_broken_by_a_deleted_line_is_warned_about_and_not_refused(
    fx: toy.Fixture, capsys, started: list[str]
) -> None:
    read = (
        "import subprocess\n\n\ndef go(argv):\n    x = subprocess.run(argv, timeout=9)\n"
        "    print(x.returncode)\n    return x.stdout\n"
    )
    committed(fx, {CODE: read})
    diff = staged(fx, {CODE: read.replace("    print(x.returncode)\n", "")})
    assert cycle(fx, ROUTES[0], diff) == 0
    assert f"advisory: {CODE}:5: {unsafe_calls.CHECK}" in capsys.readouterr().out
    assert started == [ROUTES[0]]


def test_a_dry_run_still_prints_the_prompt(fx: toy.Fixture, capsys, started: list[str]) -> None:
    assert cycle(fx, ROUTES[0], staged(fx, {CODE: SHELL}), dry=True) == 0
    assert "nothing written" in capsys.readouterr().out and started == []


@pytest.fixture
def command(fx: toy.Fixture, started: list[str], monkeypatch: pytest.MonkeyPatch) -> list[str]:
    gates: list[str] = []
    settings = {**fx.settings, "models": {"reviewer": "gpt-6-astra", "arbiter": "a"}}
    places = dataclasses.replace(two.places_for(fx), workspace=fx.tree)

    def gate(root: Path, since: str | None = None) -> tuple[int, str, str]:
        gates.append(str(root))
        return 0, "1 passed\n", "a" * 40

    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(cli, "read_reviewer_refusal", lambda *a: None)
    monkeypatch.setattr(cli, "read_task_contract", lambda *a: "")
    monkeypatch.setattr(review_io, "run_make_check", gate)
    return gates


@pytest.mark.parametrize("more", [[], ["--second"], ["--skip-check"]])
def test_the_command_refuses_before_its_gate(
    fx: toy.Fixture, capsys, started: list[str], command: list[str], more: list[str]
) -> None:
    staged(fx, {CODE: SHELL})
    before = written(fx)
    named = ["review", "--handoff", UNIT, "--reviewer", ROUTES[0], *more]
    assert cli.main(named) == before_review.REFUSED
    assert FOUND in capsys.readouterr().out
    assert command == [] and started == [] and written(fx) == before


@pytest.mark.parametrize("rel, text", [(CODE, CLEAN), ("docs/toy.md", "# A toy\n\n# b\n")])
def test_the_command_gates_and_reviews_a_clean_diff(
    fx: toy.Fixture, started: list[str], command: list[str], rel: str, text: str
) -> None:
    staged(fx, {rel: text})
    assert cli.main(["review", "--handoff", UNIT, "--reviewer", ROUTES[0]]) == 0
    assert command == [str(fx.tree)] and started == [ROUTES[0]]


def test_a_codex_task_gets_the_findings_before_its_gate_and_halts_when_they_stay(
    fx: toy.Fixture, started: list[str], command: list[str]
) -> None:
    task = crew.Task(toy.HANDOFF, "build", (CODE,), "make check", "codex", "gpt-6-astra")
    staged(fx, {CODE: SHELL})
    places = two.places_for(fx)
    asked = [
        crew_io.run_codex_cycle(fx.main, fx.settings, places, task, fx.tree, ROUTES[0])
        for _ in range(3)
    ]
    assert [word for word, _ in asked] == ["again", "again", "halted"]
    assert FOUND in asked[0][1]
    assert command == [] and started == []
    recorded = review_io.read_handoff_events(UNIT, places.dirs)
    assert {e["kind"] for e in recorded} == {"note"}
    gates = [e["summary"] for e in recorded if e["key"].startswith("gate:")]
    assert len(gates) == 3 and all("red failing=2 scope=checks" in said for said in gates)


PLAN = (
    f"# Plan: {toy.HANDOFF}\n\n## Task: parse\noutputs: `{CODE}`\n"
    "acceptance: `uv run --frozen pytest -q tests/test_gone.py`\nBuild it.\n"
)
WARNED = "names tests/test_gone.py, which neither exists nor is in Outputs"


def planned(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch) -> tuple[list | None, Path]:
    settings = {
        **fx.settings,
        "models": {"builder": "claude-opus-5-5", "reviewer": "gpt-6-astra"},
        "hooks": {"read_only_tools": [], "human_paths": [], "blocklist": []},
    }
    monkeypatch.setattr(review_run, "run_cycle", lambda *a, is_plan=False, **k: 0 if is_plan else 1)
    folder = fx.main / "logs" / "scratch" / "crew" / "R"
    tasks, _ = crew_io.run_plan_loop(
        toy.HANDOFF, fx.main, settings, two.places_for(fx), "R", None,
        lambda request, number: PLAN, "gpt-6-astra", [], None, folder,
    )  # fmt: skip
    return tasks, folder


def test_a_plan_finding_is_printed_beside_the_plan_and_the_crew_goes_on(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    level = {"permissions": {"allow": ["Bash(uv run --frozen pytest *)"]}}
    toy.write(fx.main, "control/policy/sessions/loose.json", json.dumps(level))
    tasks, folder = planned(fx, monkeypatch)
    assert [t.name for t in tasks or []] == ["parse"]
    out = capsys.readouterr().out
    assert WARNED in out and "level refuses" not in out
    assert WARNED in (folder / "plan-1-warnings.txt").read_text()


@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize("text", ["null", "[]", "", '{"permissions": 3}'])
def test_a_plan_check_that_cannot_run_says_so_and_refuses_nothing(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    toy.write(fx.main, "control/policy/sessions/loose.json", text)
    tasks, _ = planned(fx, monkeypatch)
    assert [t.name for t in tasks or []] == ["parse"]
    assert "the plan check could not run" in capsys.readouterr().out


def test_check_plan_prints_the_warning_and_stays_green(
    fx: toy.Fixture, capsys, tmp_path: Path
) -> None:
    given = tmp_path / "plan.md"
    given.write_text(PLAN)
    settings = {
        **fx.settings,
        "models": {"builder": "claude-opus-5-5", "reviewer": "gpt-6-astra"},
        "hooks": {"human_paths": [], "blocklist": []},
    }
    asked = argparse.Namespace(action="check-plan", plan=str(given))
    assert crew_io.run_crew_command(asked, fx.main, settings) == 0
    out = capsys.readouterr().out
    assert f"warning, refuses nothing: {toy.HANDOFF}:1: plan: parse: {WARNED}" in out
    assert "check-plan: green" in out


def test_no_plan_warning_is_no_line(fx: toy.Fixture) -> None:
    task = crew.Task(toy.HANDOFF, "all", (CODE,), "make check", harness="codex")
    assert plan_warnings.read_plan_warnings([task], fx.main) == []


NAMES = ["kgme/a b.py", "kgme/é.py", 'kgme/q"t.py', "kgme/tab\tname.py", "a/b/a.py"]


@pytest.mark.parametrize("rel", NAMES)
def test_a_patch_gives_each_file_with_its_text_before_and_after(fx: toy.Fixture, rel: str) -> None:
    committed(fx, {rel: "A = 1\n"})
    body = "A = 1\n" + '"""\ndiff --git a/x b/x\n+++ b/x\n"""\n'
    diff = staged(fx, {rel: body})
    (found,) = patch_io.read_changes(diff, fx.tree)
    assert (found.path, found.before, found.after) == (rel, "A = 1\n", body)


def test_a_moved_a_deleted_a_new_and_a_linked_file_are_read(fx: toy.Fixture) -> None:
    text = "".join(f"A{n} = {n}\n" for n in range(20))
    committed(fx, {"kgme/old.py": text, "kgme/gone.py": "GONE = 1\n"})
    toy.git(fx.tree, "mv", "kgme/old.py", "kgme/moved.py")
    toy.git(fx.tree, "rm", "--quiet", "kgme/gone.py")
    (fx.tree / "kgme" / "link.py").symlink_to("moved.py")
    toy.git(fx.tree, "add", "--", "kgme/link.py")
    diff = staged(fx, {"kgme/moved.py": text + "B = 1\n", "kgme/new.py": "", "kgme/n.py": "N = 1"})
    found = {c.path: (c.before, c.after) for c in patch_io.read_changes(diff, fx.tree)}
    assert found == {
        "kgme/gone.py": ("GONE = 1\n", None),
        "kgme/moved.py": (text, text + "B = 1\n"),
        "kgme/n.py": (None, "N = 1"),
        "kgme/new.py": (None, ""),
    }


@pytest.mark.parametrize("text", ["A = 1\n", "A = 1", "\n\nA = '''\n-b\n+c\n@@ d\n'''\n", ""])
def test_a_new_file_is_read_from_the_diff_where_git_does_not_hold_it(
    fx: toy.Fixture, tmp_path: Path, text: str
) -> None:
    diff = staged(fx, {CODE: text})
    (found,) = patch_io.read_changes(diff, tmp_path)
    assert (found.path, found.before, found.after) == (CODE, None, text)


@pytest.mark.situation("malformed-input")
def test_a_text_that_is_no_diff_has_no_change_and_a_half_diff_is_refused(tmp_path: Path) -> None:
    for text in ("", "\n", "diff one\n", "# Plan: HANDOFF-9000\n\n## Task: a\n"):
        assert patch_io.read_changes(text, tmp_path) == []
    head = "diff --git a/x.py b/x.py\n"
    for text in (
        "@@ -1 +1 @@\n",
        head + "index zz..yy\n@@ -1 +1 @@\n",
        "diff --git x.py x.py\nindex 1111111..2222222 100644\n@@ -1 +1 @@\n",
        "diff --cc x.py\nindex 1111111,2222222..3333333\n",
    ):
        with pytest.raises(ValueError):
            patch.parse_patch(text)


def test_the_situation_marker_is_registered(request: pytest.FixtureRequest) -> None:
    names = [line.partition("(")[0].partition(":")[0] for line in request.config.getini("markers")]
    assert names.count("situation") == 1


def test_the_reviewer_is_not_told_to_ask_for_docstrings() -> None:
    prompt = Path(__file__).resolve().parents[1] / "control" / "review" / "prompt.md"
    text = prompt.read_text(encoding="utf-8")
    assert "docstrings stating" not in text and "ADR-034" in text
