import os
import sys
import threading
from pathlib import Path

import pytest

from kgme import config, ledger, paths, review_io, review_parse, review_run
from tests.test_review import SAMPLE

ROOT = paths.root()
HANDOFF = f"HANDOFF-T{os.getpid()}W"
UNITS = (f"{HANDOFF}:one", f"{HANDOFF}:two")
FAKE = """import re, sys, time
args = sys.argv[1:]
out = args[args.index("-o") + 1]
unit = re.search(r"HANDOFF-T[0-9]+W:[a-z]+", args[-1]).group(0)
time.sleep(0.4)
open(out, "w").write(BODY.replace("Still open.", "Still open in " + unit + "."))
print('{"unit": "' + unit + '"}', flush=True)
time.sleep(0.8)
"""
FRONT = ("sources:", "verdict:", "open_blocking:")


def fake_codex(tmp_path: Path) -> str:
    folder = tmp_path / "bin"
    folder.mkdir()
    script = folder / "codex"
    script.write_text(f"#!{sys.executable}\nBODY = {SAMPLE!r}\n{FAKE}")
    script.chmod(0o755)
    return f"{folder}:{os.environ['PATH']}"


def places_for(where: Path) -> review_io.Places:
    settings = config.read_config()
    handoff_dir = where / "handoff"
    handoff_dir.mkdir(parents=True)
    (handoff_dir / "toy.md").write_text(
        f"---\nid: {HANDOFF}\ntype: handoff\n---\n\n# Toy\n\n## What\nA toy.\n\n"
        "## Acceptance test\nNone.\n"
    )
    payloads = paths.payloads_dir(settings) / "test" / f"{os.getpid()}-{where.parent.name}"
    return review_io.Places(
        dirs=ledger.Dirs(where / "ledger", where / "trace", ("Read",)),
        audit_dir=where / "audit",
        scratch=where / "scratch",
        payloads=payloads / where.name,
        handoff_dir=handoff_dir,
        prompt_path=paths.review_prompt(settings),
        root=ROOT,
    )


def cycle(unit: str, places: review_io.Places) -> int:
    return review_run.run_cycle(unit, "fake", "", f"diff of {unit}\n", places, False, backoff=())


def given(unit: str, places: review_io.Places) -> dict:
    audits = list(places.audit_dir.glob(f"AUDIT-*-review-{unit.lower()}-cycle-1.md"))
    assert len(audits) == 1, unit
    text = audits[0].read_text()
    outcome = review_io.read_handoff_events(unit, places.dirs)[-1]
    return {
        "findings": review_parse.section(text, "Findings"),
        "front": [line for line in text.splitlines() if line.startswith(FRONT)],
        "stream": (ROOT / outcome["payload_ref"]).read_text(),
        "patch": review_io.read_text(review_io.unit_file(places.scratch, unit, ".patch")),
        "sha": review_io.read_text(review_io.unit_file(places.scratch, unit, ".sha")),
    }


@pytest.mark.blocking
def test_two_units_reviewed_together_give_what_each_gives_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", fake_codex(tmp_path))
    alone = places_for(tmp_path / "alone")
    for unit in UNITS:
        assert cycle(unit, alone) == 1
    together = places_for(tmp_path / "together")
    start = threading.Barrier(len(UNITS))
    codes: dict[str, int] = {}

    def run(unit: str) -> None:
        start.wait()
        codes[unit] = cycle(unit, together)

    threads = [threading.Thread(target=run, args=(unit,)) for unit in UNITS]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert codes == dict.fromkeys(UNITS, 1)
    for unit in UNITS:
        mine = given(unit, alone)
        assert f"Still open in {unit}." in mine["findings"] and unit in mine["stream"]
        assert mine["patch"] == f"diff of {unit}\n"
        assert mine["sha"].strip() == review_io.sha256_text(mine["patch"])[:16]
        assert given(unit, together) == mine, unit
