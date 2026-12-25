import pytest

from kgme.checks import (
    acceptance,
    comments,
    exceptions,
    intents,
    live_state,
    outputs,
    plan,
    situations,
)
from kgme.checks import unsafe_calls as unsafe
from kgme.checks.acceptance import Result
from kgme.checks.change import Change, Finding
from kgme.checks.exceptions import Allowed
from kgme.crew import Task, parse_plan

RUN = "import subprocess\n\n\ndef go(argv):\n"
TWICE = "    x = subprocess.run(argv, timeout=9)\n" * 2
WALK = "import os\n\n\ndef go(top):\n    return [d for d, _, _ in "


def added(text: str, path: str = "kgme/toy.py") -> list[Change]:
    return [Change(path, None, text)]


def said(findings: list[Finding]) -> list[str]:
    return [f.text for f in findings]


@pytest.mark.blocking
@pytest.mark.parametrize(
    "text, expected",
    [
        (RUN + "    subprocess.run(argv, shell=True, check=True, timeout=9)\n", [unsafe.SHELL]),
        (RUN + "    subprocess.run(argv, shell=argv, check=True, timeout=9)\n", [unsafe.SHELL]),
        ("import os\nos.system('ls')\n", [unsafe.SHELL]),
        (RUN + "    subprocess.run(argv, check=True)\n", [unsafe.NO_TIMEOUT]),
        (RUN + "    subprocess.run(argv, check=True, timeout=None)\n", [unsafe.NO_TIMEOUT]),
        ("from subprocess import run as go\ngo(['ls'], check=True)\n", [unsafe.NO_TIMEOUT]),
        ("import subprocess as sp\nsp.check_output(['ls'])\n", [unsafe.NO_TIMEOUT]),
        (RUN + "    r = subprocess.run\n    r(argv, check=True)\n", [unsafe.NO_TIMEOUT]),
        (RUN + "    subprocess.run(argv, timeout=9)\n", [unsafe.UNREAD]),
        (RUN + "    subprocess.run(argv, check=False, timeout=9)\n", [unsafe.UNREAD]),
        (RUN + "    return subprocess.run(argv, timeout=9).stdout\n", [unsafe.UNREAD]),
        (RUN + "    x = subprocess.run(argv, timeout=9)\n    return x.stdout\n", [unsafe.UNREAD]),
        (RUN + TWICE + "    return x.returncode\n", [unsafe.UNREAD]),
        (RUN + "    subprocess.Popen(argv)\n", [unsafe.UNREAD]),
        (
            RUN + "    p = subprocess.Popen(argv)\n    p.wait()\n    return p.returncode\n",
            [unsafe.NO_TIMEOUT],
        ),
        (RUN + "    p = subprocess.Popen(argv)\n    p.communicate(None, 9)\n", [unsafe.UNREAD]),
        (WALK + "os.walk(top)]\n", [unsafe.NO_ONERROR]),
        (WALK + "os.walk(top, onerror=None)]\n", [unsafe.NO_ONERROR]),
    ],
)
def test_an_unsafe_call_is_refused(text: str, expected: list[str]) -> None:
    assert said(unsafe.check_unsafe_calls(added(text))) == expected


@pytest.mark.blocking
@pytest.mark.parametrize(
    "text",
    [
        RUN + "    subprocess.run(argv, check=True, timeout=9, shell=False)\n",
        RUN + "    return subprocess.run(argv, timeout=9)\n",
        RUN + "    return subprocess.run(argv, timeout=9).returncode\n",
        RUN + "    x = subprocess.run(argv, timeout=9)\n    return x.returncode == 0\n",
        RUN + "    if (x := subprocess.run(argv, timeout=9)).returncode:\n        raise OSError\n",
        RUN + "    x = subprocess.run(argv, timeout=9)\n    return judge(x)\n",
        RUN + "    p = subprocess.Popen(argv)\n    return p.wait(9)\n",
        RUN + "    with subprocess.Popen(argv) as p:\n        p.wait(timeout=9)\n"
        "    return p.returncode\n",
        WALK + "os.walk(top, onerror=print)]\n",
        WALK + "os.walk(top, True, print)]\n",
        RUN + "    def held(*a, **kw):\n        return subprocess.run(*a, **kw)\n    return held\n",
        RUN + "    real = subprocess.run\n    return real\n\n\ndef other(real):\n"
        "    real = judge\n    real('x')\n",
        "TEXT = 'subprocess.run(argv, shell=True)'\n",
        "def go(app):\n    app.run('x')\n    app.walk('x')\n",
    ],
)
def test_a_safe_call_passes(text: str) -> None:
    assert unsafe.check_unsafe_calls(added(text)) == []


@pytest.mark.blocking
def test_only_what_the_diff_adds_or_breaks_is_judged() -> None:
    old = RUN + "    subprocess.run(argv)\n"
    grown = old + "\n\ndef other():\n    return 1\n"
    assert unsafe.check_unsafe_calls([Change("kgme/toy.py", old, grown)]) == []
    assert unsafe.check_unsafe_calls([Change("kgme/toy.py", old, None)]) == []
    twice = old + "    subprocess.run(argv)\n"
    assert len(unsafe.check_unsafe_calls([Change("kgme/toy.py", old, twice)])) == 2
    read = RUN + "    x = subprocess.run(argv, timeout=9)\n    return x.returncode\n"
    dropped = read.replace("return x.returncode", "return x.stdout")
    found = unsafe.check_unsafe_calls([Change("kgme/toy.py", read, dropped)])
    assert [(f.line, f.where, f.text) for f in found] == [(5, "go", unsafe.UNREAD)]


@pytest.mark.blocking
def test_a_renamed_function_does_not_bring_its_old_findings_back() -> None:
    old = 'import subprocess\n\n\ndef go(argv):\n    """Go."""\n    subprocess.run(argv)\n'
    diff = [Change("kgme/toy.py", old, old.replace("def go", "def went"))]
    assert unsafe.check_unsafe_calls(diff) == []
    assert comments.check_comments(diff) == []


@pytest.mark.blocking
@pytest.mark.situation("malformed-input")
def test_python_that_does_not_parse_is_refused_not_skipped() -> None:
    broken = added("def go(:\n")
    assert "not readable as Python" in unsafe.check_unsafe_calls(broken)[0].text
    assert "not readable as Python" in comments.check_comments(broken)[0].text


@pytest.mark.blocking
def test_a_named_exception_lifts_one_finding_and_no_other() -> None:
    body = "    subprocess.run(argv, check=True)\n"
    diff = added(RUN + body + "\n\ndef other(argv):\n" + body)
    entry = Allowed("toy", unsafe.CHECK, "kgme/toy.py", "go", "ends when he closes it")
    assert [f.where for f in unsafe.check_unsafe_calls(diff, (entry,))] == ["other"]
    elsewhere = Allowed("toy", unsafe.CHECK, "kgme/other.py", "*", "another file")
    assert len(unsafe.check_unsafe_calls(diff, (elsewhere,))) == 2


@pytest.mark.blocking
def test_every_exception_has_its_own_name_and_a_reason() -> None:
    names = [entry.name for entry in exceptions.ALLOWED]
    assert len(set(names)) == len(names)
    assert all(entry.reason and entry.path and entry.where for entry in exceptions.ALLOWED)


HANDOFF = """# A handoff

## Acceptance test
1. `make check` passes.
2. `kgme land` twice exits 3, and `kgme status` prints `PASS`.
3. One real landing goes through from his go. (judge: conductor)

## Decisions
- `git push` passes.
"""
GREEN = [
    Result(1, "make check", 0),
    Result(2, "kgme land", 3),
    Result(2, "kgme status", 0, "HANDOFF-9001 PASS\n"),
]


def section(*lines: str) -> str:
    return "\n".join(["## Acceptance test", *lines, ""])


def closed(handoff: str, results: list[Result]) -> list[str]:
    return said(acceptance.check_close(handoff, results))


@pytest.mark.blocking
def test_the_lines_carry_their_commands_expectations_and_judge() -> None:
    lines = acceptance.parse_acceptance(HANDOFF)
    assert [line.number for line in lines] == [1, 2, 3]
    assert [[c.text for c in line.commands] for line in lines] == [
        ["make check"],
        ["kgme land", "kgme status"],
        [],
    ]
    assert [(c.exit, c.prints) for c in lines[1].commands] == [(3, None), (0, "PASS")]
    assert [line.judge for line in lines] == [None, None, "conductor"]


@pytest.mark.blocking
def test_a_close_with_every_line_green_or_judged_passes() -> None:
    assert acceptance.check_close(HANDOFF, GREEN) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "results, expected",
    [
        (GREEN[1:], "`make check` has no result"),
        ([Result(1, "make check", 2), *GREEN[1:]], "`make check` exited 2, expected 0"),
        ([Result(1, "make check", None), *GREEN[1:]], "`make check` did not finish"),
        ([GREEN[0], Result(2, "kgme land", 0), GREEN[2]], "`kgme land` exited 0, expected 3"),
        ([*GREEN[:2], Result(2, "kgme status", 0, "BLOCK")], "`kgme status` did not print `PASS`"),
        ([*GREEN, Result(1, "make check", 1)], "`make check` exited 1, expected 0"),
        ([*GREEN[1:], Result(3, "make check", 0)], "`make check` has no result"),
        ([*GREEN, Result(3, "one landing", 1)], "its judge recorded a failure"),
    ],
)
def test_a_close_is_refused_for_a_missing_or_failed_result(
    results: list[Result], expected: str
) -> None:
    assert closed(HANDOFF, results) == [expected]


@pytest.mark.blocking
@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize(
    "line, expected",
    [
        ("1. The report quotes both cases.", acceptance.NO_JUDGE),
        ("1. The report quotes `kgme/land.py`.", acceptance.NO_JUDGE),
        ("1. A cold reader follows it. (judge: )", acceptance.NO_JUDGE),
        ("1. `kgme status` shows the last three merges.", acceptance.NO_EXPECTATION),
        ("1. `make check | tail` passes.", "`make check | tail` needs a shell"),
        ("1. `make 'check` passes.", "`make 'check` cannot be split: No closing quotation"),
        ("1. `` passes.", acceptance.NO_JUDGE),
    ],
)
def test_a_line_code_cannot_decide_and_nobody_judges_is_refused(line: str, expected: str) -> None:
    assert expected in closed(section(line), [])


@pytest.mark.blocking
@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize("handoff", ["", "# A handoff\n", section(), section("```", "", "```")])
def test_a_handoff_with_no_acceptance_line_is_refused(handoff: str) -> None:
    assert closed(handoff, []) == [acceptance.NO_LINES]


@pytest.mark.blocking
def test_a_line_runs_over_its_nested_and_wrapped_text() -> None:
    text = section("1. Both pass:", "   - `make check`", "   - `uv run", "     pytest`", "", "Rest")
    first, second = acceptance.parse_acceptance(text)
    assert [(c.text, c.expected) for c in first.commands] == [
        ("make check", True),
        ("uv run pytest", True),
    ]
    assert (second.text, second.commands) == ("Rest", ())


@pytest.mark.blocking
def test_a_heading_inside_a_fence_does_not_end_the_section() -> None:
    text = section("```", "## not a heading", "```", "1. `make check` passes.")
    assert [c.text for line in acceptance.parse_acceptance(text) for c in line.commands] == [
        "make check"
    ]


@pytest.mark.blocking
def test_every_acceptance_section_counts() -> None:
    text = section("1. `make check` passes.") + section("1. `git status` passes.")
    assert closed(text, [Result(1, "make check", 0)]) == ["`git status` has no result"]


OUTPUTS = "## Outputs\n- `kgme/toy.py`, `kgme/toys/`\n- one report under `docs/audit/`\n"
TREE = {"kgme/toy.py": b"x = 1\n", "kgme/toys/__init__.py": b"", "kgme/toys/a.py": b"y = 1\n"}
REPORT = {"docs/audit/toy.md": b"# Toy\n", "docs/audit/old.md": b"# Old\n"}


@pytest.mark.blocking
def test_delivered_outputs_pass() -> None:
    files = TREE | REPORT
    changed = set(files) - {"docs/audit/old.md"}
    assert outputs.check_outputs(OUTPUTS, files, changed) == []
    untracked = OUTPUTS + "- notes in `logs/scratch/`\n"
    assert outputs.check_outputs(untracked, files, changed) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "gone, blank, expected",
    [
        ("kgme/toy.py", "", ("kgme/toy.py", "missing")),
        ("", "kgme/toy.py", ("kgme/toy.py", "empty")),
        ("docs/audit/toy.md", "", ("docs/audit/", "the diff puts no file with content here")),
    ],
)
def test_a_missing_or_empty_output_is_refused(
    gone: str, blank: str, expected: tuple[str, str]
) -> None:
    files = {p: b" \n" if p == blank else t for p, t in (TREE | REPORT).items() if p != gone}
    found = outputs.check_outputs(OUTPUTS, files, set(files) - {"docs/audit/old.md"})
    assert [(f.path, f.text) for f in found] == [expected]


@pytest.mark.blocking
def test_an_empty_file_in_a_delivered_folder_is_refused() -> None:
    files = TREE | REPORT | {"kgme/toys/b.py": b""}
    found = outputs.check_outputs(OUTPUTS, files, set(files))
    assert [(f.path, f.text) for f in found] == [("kgme/toys/b.py", "empty")]
    assert said(outputs.check_outputs("## What\nx\n", files, set())) == [
        "the handoff names no Outputs"
    ]


HEAD = (
    "from pathlib import Path\nfrom kgme import config, ledger, paths\n"
    "ROOT = paths.root()\nHERE = Path(__file__).resolve().parent\n\n\ndef test_it(tmp_path):\n"
)


@pytest.mark.blocking
@pytest.mark.parametrize(
    "line",
    [
        "(ROOT / 'kgme.toml').read_text()",
        "config.read_config(HERE.parent / 'kgme.toml')",
        "open(Path(__file__).parents[1] / 'kgme.toml')",
        "Path('docs/readers/review-loop.md').read_text()",
        "(ROOT / 'docs' / 'readers').glob('*.md')",
        "(ROOT / 'docs').glob('readers/*.md')",
        "Path(ROOT, 'docs', 'readers', tmp_path.name).read_text()",
        "next((ROOT / 'logs/ledger').iterdir())",
        "ledger.read()",
        "ledger.read(ledger.read_base_dirs({}, ROOT))",
        "ledger.append({})",
        "where = paths.resolve('kgme.toml')\n    where.read_bytes()",
        "[(ROOT / n).read_text() for n in ('uv.lock', 'kgme.toml')]",
        "config.config_path = lambda: ROOT / 'kgme.toml'",
        "import os\n    open(os.path.join(ROOT, 'kgme.toml'))",
        "open(f'{ROOT}/kgme.toml')",
    ],
)
def test_a_test_that_opens_live_state_is_refused(line: str) -> None:
    text = f"{HEAD}    {line}\n"
    found = live_state.check_live_state(added(text, "tests/test_toy.py"))
    assert len(found) == 1 and found[0].where == "test_it"
    assert live_state.check_live_state(added(text, "tests/test_live_config.py")) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "line",
    [
        "(tmp_path / 'kgme.toml').write_text(config.config_path().read_text())",
        "config.read_config(tmp_path / 'kgme.toml')",
        "(ROOT / 'docs/readers/x.md').write_text",
        "assert decide(ROOT / 'kgme.toml') == 'refused'",
        "(HERE / 'fixtures' / 'config.toml').read_text()",
        "(ROOT / 'logs/ledger-test').iterdir()",
        "ledger.read(ledger.read_base_dirs({}, tmp_path))",
        "ledger.append({}, dirs)",
        "ledger.read_main_checkout(ROOT)",
        "chdir(tmp_path)\n    Path('kgme.toml').read_text()",
        "ROOT = tmp_path\n    (ROOT / 'kgme.toml').read_text()",
    ],
)
def test_a_test_on_its_own_copy_passes(line: str) -> None:
    assert live_state.check_live_state(added(f"{HEAD}    {line}\n", "tests/test_toy.py")) == []


@pytest.mark.blocking
def test_only_tests_are_judged_for_live_state() -> None:
    text = "from kgme import paths\n(paths.root() / 'kgme.toml').read_text()\n"
    assert live_state.check_live_state(added(text)) == []


PLAN = """# Plan: HANDOFF-9048

## Task: parse
outputs: `kgme/toy_parse.py`, `tests/test_toy_parse.py`
acceptance: `uv run --frozen pytest -q tests/test_toy_parse.py::test_a -k "a or b"`
Parse the lines `kgme/old.py:12` reads; notes go to `logs/scratch/notes.md`, not `../x/y.md`.

## Task: wire
outputs: `kgme/toy_wire.py`
acceptance: `uv run --frozen pytest -q tests/test_toy_parse.py`
after: parse
Wire it in.
"""
LEVELS = {"loose": ["Read", "Bash(make check)", "Bash(uv run --frozen pytest *)"]}
FILES = {"kgme/old.py", "tests/test_old.py"}


@pytest.mark.blocking
def test_a_sound_plan_passes() -> None:
    assert plan.check_tasks(parse_plan(PLAN), LEVELS, FILES) == []
    exact = Task("HANDOFF-9048", "all", ("kgme/a.py",), "make check")
    assert plan.check_tasks([exact], LEVELS, FILES) == []
    dotted = Task("HANDOFF-9048", "all", ("kgme/a.py",), "kgme agent gap build.builder")
    assert plan.check_tasks([dotted], {"loose": ["Bash(kgme agent *)"]}, FILES) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("uv run --frozen pytest -q tests/test_toy_parse.py::", "pytest tests/test_toy_parse.py::",
         ["the loose level refuses its acceptance command"]),
        (' -k "a or b"', " | tail", ["its acceptance command needs a shell"]),
        ("tests/test_toy_parse.py::test_a", "tests/test_gone.py",
         ["names tests/test_gone.py, which neither exists nor is in Outputs"]),
        ("`kgme/old.py:12`", "`kgme/gone.py`",
         ["names kgme/gone.py, which neither exists nor is in Outputs"]),
        ("after: parse\n", "",
         ["names tests/test_toy_parse.py, which neither exists nor is in Outputs"]),
    ],
)  # fmt: skip
def test_a_plan_a_builder_cannot_run_is_refused(old: str, new: str, expected: list[str]) -> None:
    assert old in PLAN
    assert said(plan.check_tasks(parse_plan(PLAN.replace(old, new)), LEVELS, FILES)) == expected


@pytest.mark.blocking
def test_a_level_with_no_rules_refuses_every_command() -> None:
    task = Task("HANDOFF-9048", "all", ("kgme/a.py",), "make check")
    assert said(plan.check_tasks([task], {}, FILES)) == [
        "the loose level refuses its acceptance command"
    ]
    codex = Task("HANDOFF-9048", "all", ("kgme/a.py",), "make check", harness="codex")
    assert plan.check_tasks([codex], {}, FILES) == []


INTENT = {"id": "A", "kind": "intent", "ref": None}
OUTCOME = {"id": "B", "kind": "outcome", "ref": "A"}


@pytest.mark.blocking
def test_an_outcome_names_its_intent() -> None:
    assert intents.check_events([INTENT, OUTCOME, {"id": "C", "kind": "note"}]) == []
    assert intents.check_events([OUTCOME]) == []
    assert said(intents.check_events([INTENT, OUTCOME | {"ref": None, "parent": "A"}])) == [
        intents.UNNAMED
    ]
    assert said(intents.check_events([OUTCOME, {"id": "D", "kind": "outcome", "ref": "B"}])) == [
        intents.NOT_AN_INTENT
    ]


@pytest.mark.blocking
@pytest.mark.parametrize(
    "arguments, expected",
    [
        ("kind='outcome', parent=x", [intents.UNNAMED]),
        ("kind='outcome', ref=None", [intents.UNNAMED]),
        ("kind='outcome', ref=x", []),
        ("kind='intent'", []),
        ("kind='outcome', **rest", []),
    ],
)
def test_code_that_writes_an_outcome_passes_its_ref(arguments: str, expected: list[str]) -> None:
    diff = added(f"from kgme import events\nevents.make_event({arguments})\n")
    assert said(intents.check_outcome_calls(diff)) == expected


@pytest.mark.blocking
@pytest.mark.parametrize(
    "path, text, expected",
    [
        ("kgme/toy.py", "x = 1  # why\n", [(1, comments.COMMENT)]),
        ("kgme/toy.py", "x = 1  # noqa: F401 kept for old callers\n", [(1, comments.COMMENT)]),
        ("kgme/toy.py", '"""Module."""\n', [(1, comments.DOCSTRING)]),
        ("kgme/toy.py", 'def go():\n    """Go."""\n', [(2, comments.DOCSTRING)]),
        ("kgme/toy.py", 'class A:\n    x = 1\n    "why"\n', [(3, comments.LOOSE_STRING)]),
        ("kgme/toy.py", "def go():\n    return 1  # why\n", [(2, comments.COMMENT)]),
        ("control/hooks/toy.sh", "#!/bin/sh\n# why\nls\n", [(2, comments.COMMENT)]),
        ("cockpit/static/toy.js", "// why\nlet x = 1\n", [(1, comments.COMMENT)]),
    ],
)
def test_an_added_comment_or_docstring_is_refused(
    path: str, text: str, expected: list[tuple[int, str]]
) -> None:
    assert [(f.line, f.text) for f in comments.check_comments(added(text, path))] == expected


@pytest.mark.blocking
@pytest.mark.parametrize(
    "path, text",
    [
        ("kgme/toy.py", "#!/usr/bin/env python\nx = 1  # noqa: E501\ny = []  # type: ignore[a]\n"),
        ("kgme/toy.py", "x = [1]  # fmt: skip\ny = 1  # noqa: F401  # type: ignore\n"),
        ("kgme/toy.py", "x = '# not a comment'\ny = '''\n# nor this\n'''\n"),
        ("docs/audit/toy.py", "# his folder\n"),
        ("cockpit/static/vendor/three/three.js", "// theirs\n"),
        ("docs/toy.md", "# A title\n"),
        ("kgme.toml", "# his words\n"),
    ],
)
def test_a_line_a_tool_reads_and_his_own_files_pass(path: str, text: str) -> None:
    assert comments.check_comments(added(text, path)) == []


@pytest.mark.blocking
def test_a_comment_finding_names_its_function() -> None:
    text = "# top\nclass A:\n    def go(self):\n        return 1  # why\n"
    assert [f.where for f in comments.check_comments(added(text))] == ["<module>", "A.go"]


@pytest.mark.blocking
def test_a_comment_already_there_is_not_the_diffs() -> None:
    old = '"""Module."""\n# why\nx = 1\n'
    assert comments.check_comments([Change("kgme/toy.py", old, old + "y = 2\n")]) == []


SITUATIONS = {
    "several-steps": "def go(a, b):\n    a.write_text('x')\n    b.unlink()\n",
    "malformed-input": "import json\n\n\ndef go(text):\n    return json.loads(text)\n",
    "input-path": "def go(root, name: str):\n    return root / name\n",
    "current-folder": "from pathlib import Path\nHERE = Path.cwd()\n",
    "longest-names": "def go(n):\n    make_event(kind='note', summary=f'did {n}')\n",
}


@pytest.mark.blocking
@pytest.mark.parametrize("situation", sorted(SITUATIONS))
def test_a_situation_needs_a_test_with_its_marker(situation: str) -> None:
    code = added(SITUATIONS[situation])
    found = situations.check_situations(code)
    assert len(found) == 1 and situation in found[0].text
    marked = f"@pytest.mark.situation('{situation}')\ndef test_it():\n    assert True\n"
    other = marked.replace(situation, "another")
    assert situations.check_situations(code + added(marked, "tests/test_toy.py")) == []
    assert len(situations.check_situations(code + added(other, "tests/test_toy.py"))) == 1
    already = [Change("tests/test_toy.py", marked, marked + "\nx = 1\n")]
    assert len(situations.check_situations(code + already)) == 1


@pytest.mark.blocking
@pytest.mark.parametrize(
    "text",
    [
        "def go(a):\n    a.write_text('x')\n",
        "def go(a, b):\n    return a.replace('x', 'y').replace('y', b)\n",
        "def go(a: int, b: int):\n    return a / b\n",
        "def go(rows):\n    for row in rows:\n        write_stderr(row)\n",
        "def go(root, name: str):\n    return root / 'fixed'\n",
        "def go():\n    make_event(kind='note', summary='done')\n",
    ],
)
def test_plain_code_needs_no_marker(text: str) -> None:
    assert situations.check_situations(added(text)) == []


@pytest.mark.blocking
def test_a_second_write_or_a_new_parser_is_seen_where_it_is_added() -> None:
    old = "def go(a, b):\n    b.unlink()\n"
    grown = "def go(a, b):\n    a.write_text('x')\n    b.unlink()\n"
    found = situations.check_situations([Change("kgme/toy.py", old, grown)])
    assert [(f.line, f.where) for f in found] == [(2, "go")]
    parser = "def parse_toy(text):\n    x = 1\n    return text.split()\n"
    assert len(situations.check_situations(added(parser))) == 1
    changed = parser.replace("x = 1", "x = 2")
    assert situations.check_situations([Change("kgme/toy.py", parser, changed)]) == []


@pytest.mark.blocking
def test_a_file_opened_to_write_is_a_write_and_one_opened_to_read_is_not() -> None:
    text = "def go(a, b):\n    open(a, 'w')\n    b.open(mode='ab')\n"
    assert "several-steps" in situations.check_situations(added(text))[0].text
    read = "def go(a, b):\n    open(a)\n    open(b, 'rb')\n    b.open('r')\n    open('wax')\n"
    assert situations.check_situations(added(read)) == []


@pytest.mark.blocking
def test_a_write_inside_a_loop_is_several_steps() -> None:
    text = "def go(paths):\n    for path in paths:\n        path.unlink()\n"
    assert "several-steps" in situations.check_situations(added(text))[0].text
