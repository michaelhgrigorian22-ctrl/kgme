import argparse
import hashlib
import json
import re
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from kgme import cheap, classes, cli, diff_lane, ledger, session, toolbox

REPO = Path(__file__).resolve().parents[1]
MODEL = "hermes-5-405b"
TIER1 = "/".join(("memory", "pri" + "vate"))
ROW_FOR = (
    "a reviewer of diffs; served by Nous Research (response 2026-12-01); Nous policy 2026-11-10"
)


def toolbox_text(for_cell: str = ROW_FOR, name: str = MODEL, kind: str = "model") -> str:
    header = "| " + " | ".join(toolbox.COLUMNS) + " |"
    rule = "|" + "---|" * len(toolbox.COLUMNS)
    cells = [
        name, kind, for_cell, "https://portal.nousresearch.com", "proprietary", "1",
        "machine: portal", "0" * 64, "inference-api.nousresearch.com:443", "—", "HANDOFF-0107",
    ]  # fmt: skip
    return "\n".join([header, rule, "| " + " | ".join(cells) + " |", ""])


def rows_of(text: str) -> list:
    return toolbox.parse_rows(text)[0]


def nous_settings(**providers: object) -> dict:
    base = {
        "anthropic": "tier2",
        "openai": "tier2",
        "ollama-cloud": "code",
        "nous": "diff",
        "nous_tier2": [MODEL],
        "nous_privacy_mode": "2026-11-20",
        "nous_policy": "2026-11-10",
    }
    base.update(providers)
    return {
        "models": {"builder": "claude-opus-5-5"},
        "providers": base,
        "paths": {"tier1_paths": [TIER1]},
    }


@pytest.mark.blocking
def test_an_unlisted_nous_id_resolves_to_diff() -> None:
    settings = nous_settings(nous_tier2=[])
    rows = rows_of(toolbox_text())
    assert settings["providers"]["nous_tier2"] == []
    assert classes.read_class(settings, "nous", MODEL, rows) == "diff"
    assert classes.listed_below_tier2(settings, rows) == []
    assert toolbox.check_nous(rows, settings) == []
    missing = nous_settings()
    del missing["providers"]["nous_tier2"]
    assert classes.read_class(missing, "nous", MODEL, rows) == "diff"
    assert classes.listed_below_tier2(missing, rows) == []


@pytest.mark.blocking
def test_a_listed_id_with_full_evidence_resolves_to_tier2() -> None:
    assert classes.read_class(nous_settings(), "nous", MODEL, rows_of(toolbox_text())) == "tier2"


@pytest.mark.blocking
def test_a_listed_id_without_a_row_resolves_to_diff() -> None:
    assert classes.read_class(nous_settings(), "nous", MODEL, []) == "diff"
    other = rows_of(toolbox_text(name="hermes-5-70b"))
    assert classes.read_class(nous_settings(), "nous", MODEL, other) == "diff"
    harness = rows_of(toolbox_text(kind="harness"))
    assert classes.read_class(nous_settings(), "nous", MODEL, harness) == "diff"


@pytest.mark.blocking
def test_a_listed_id_whose_row_has_another_policy_date_resolves_to_diff() -> None:
    stale = ROW_FOR.replace("Nous policy 2026-11-10", "Nous policy 2026-09-01")
    rows = rows_of(toolbox_text(stale))
    assert classes.read_class(nous_settings(), "nous", MODEL, rows) == "diff"


@pytest.mark.blocking
def test_a_listed_id_whose_row_lacks_the_lab_response_resolves_to_diff() -> None:
    rows = rows_of(toolbox_text("a reviewer of diffs; Nous policy 2026-11-10"))
    assert classes.read_class(nous_settings(), "nous", MODEL, rows) == "diff"


@pytest.mark.blocking
@pytest.mark.parametrize("privacy", ["", "on", "2026-13-40", None, 20261120])
def test_a_listed_id_without_a_privacy_mode_date_resolves_to_diff(privacy: object) -> None:
    settings = nous_settings(nous_privacy_mode=privacy)
    assert classes.read_class(settings, "nous", MODEL, rows_of(toolbox_text())) == "diff"


@pytest.mark.blocking
def test_a_near_miss_id_is_not_an_exact_match() -> None:
    settings = nous_settings(nous_tier2=[MODEL.upper(), MODEL + " "])
    assert classes.read_class(settings, "nous", MODEL, rows_of(toolbox_text())) == "diff"
    assert classes.read_class(nous_settings(nous_tier2=MODEL), "nous", MODEL, []) == "diff"


@pytest.mark.blocking
def test_nous_with_class_none_stays_none_when_unlisted() -> None:
    settings = nous_settings(nous="none", nous_tier2=[])
    assert classes.read_class(settings, "nous", MODEL, rows_of(toolbox_text())) == "none"


@pytest.mark.blocking
def test_other_providers_keep_their_class() -> None:
    settings = nous_settings()
    rows = rows_of(toolbox_text())
    assert classes.read_class(settings, "anthropic", "claude-opus-5-5", rows) == "tier2"
    assert classes.read_class(settings, "ollama-cloud", "glm-5", rows) == "code"
    assert classes.read_class(settings, "nobody", "x", rows) is None


@pytest.mark.blocking
def test_cheap_read_model_resolves_a_nous_key_through_its_class() -> None:
    settings = nous_settings(nous_tier2=[])
    settings["models"] |= {"scout": MODEL, "scout_provider": "nous"}
    assert cheap.read_model(settings, "scout") == (MODEL, "nous", "diff")
    listed = nous_settings()
    listed["models"] |= {"scout": MODEL, "scout_provider": "nous"}
    assert cheap.read_model(listed, "scout", rows_of(toolbox_text()))[2] == "tier2"


@pytest.mark.blocking
def test_build_input_is_the_three_texts_in_order_and_nothing_else() -> None:
    instruction, handoff = "Review this.\n", "---\nid: HANDOFF-0999\n---\n"
    patch = "diff --git a/x b/x\n"
    assert diff_lane.build_input(instruction, handoff, patch) == instruction + handoff + patch
    assert diff_lane.build_input("a", "b", "c").encode() == b"abc"


def write_lane(tmp_path: Path, monkeypatch, settings: dict | None = None) -> SimpleNamespace:
    handoff_dir = tmp_path / "docs" / "handoff"
    (handoff_dir / "proposed").mkdir(parents=True)
    toy = "---\nid: HANDOFF-0999\nstatus: open\n---\n\n# Toy\n"
    (handoff_dir / "2026-12-03-toy.md").write_text(toy)
    (handoff_dir / "proposed" / "x.md").write_text("---\nid: HANDOFF-0998\n---\n")
    memory = tmp_path / "memory" / "inbox"
    memory.mkdir(parents=True)
    (memory / "friction-log.md").write_text("---\nid: HANDOFF-0997\n---\nprivate\n")
    dirs = ledger.Dirs(tmp_path / "logs" / "ledger", tmp_path / "logs" / "trace", ())
    chosen = settings or nous_settings()
    monkeypatch.setattr(diff_lane.config, "read_config", lambda *a, **k: chosen)
    return SimpleNamespace(handoff_dir=handoff_dir, dirs=dirs, root=tmp_path, tree=tmp_path)


def prefixed(path: str, src: str, dst: str) -> str:
    return (
        f"diff --git {src}{path} {dst}{path}\n--- {src}{path}\n+++ {dst}{path}\n"
        "@@ -1 +1 @@\n-a\n+b\n"
    )


def touching(path: str) -> str:
    return prefixed(path, "a/", "b/")


PATCH = touching("kgme/x.py")


def ledger_events(places: SimpleNamespace) -> list[dict]:
    found = []
    for path in sorted(places.dirs.ledger.rglob("*.jsonl")):
        found += [json.loads(line) for line in path.read_text().splitlines() if line]
    return found


class Sender:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def __call__(self, model: str, text: str) -> str:
        self.calls.append((model, text))
        return "VERDICT: PASS"


@pytest.mark.blocking
def test_run_diff_sends_the_built_input_and_records_intent_and_outcome(
    tmp_path: Path, monkeypatch
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    reply = diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", PATCH, places, send)
    assert reply == "VERDICT: PASS"
    assert len(send.calls) == 1
    model, text = send.calls[0]
    handoff = (places.handoff_dir / "2026-12-03-toy.md").read_text()
    assert model == MODEL
    assert text == diff_lane.build_input(diff_lane.INSTRUCTION, handoff, PATCH)
    assert str(tmp_path) not in text
    found = ledger_events(places)
    assert [e["kind"] for e in found] == ["intent", "outcome"]
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert all(e["payload_sha256"] == digest for e in found)
    assert all("class diff" in e["summary"] for e in found)
    assert found[1]["status"] == "ok" and found[1]["parent"] == found[0]["id"]


@pytest.mark.blocking
@pytest.mark.parametrize(
    "handoff_id",
    [
        "memory/inbox/friction-log.md", "HANDOFF-0997", "HANDOFF-0998", "HANDOFF-0999:task",
        "../HANDOFF-0999", "", "HANDOFF-0999\n",
    ],
)  # fmt: skip
def test_run_diff_refuses_a_handoff_id_that_names_no_adopted_handoff(
    tmp_path: Path, monkeypatch, handoff_id: str
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", handoff_id, PATCH, places, send)
    assert send.calls == [] and ledger_events(places) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "touched",
    [
        "memory/notes/thesis.md", "logs/ledger/2026-12.jsonl", TIER1 + "/x.md",
        "Memory/Notes/a.md", "./memory/notes/a.md", "kgme/../memory/notes/a.md", "memory",
    ],
)  # fmt: skip
def test_run_diff_refuses_a_patch_that_touches_the_vault_logs_or_tier1(
    tmp_path: Path, monkeypatch, touched: str
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", PATCH + touching(touched), places, send)
    assert send.calls == [] and ledger_events(places) == []


PREFIXES = [
    ("c/", "i/"), ("i/", "w/"), ("src/", "dst/"), ("a/kgme/", "b/kgme/"), ("", ""),
    ("x y/", "x y/"),
]  # fmt: skip


@pytest.mark.blocking
@pytest.mark.parametrize("src, dst", PREFIXES)
@pytest.mark.parametrize("touched", ["memory/notes/thesis.md", "logs/ledger/2026-12.jsonl"])
def test_run_diff_refuses_a_vault_path_under_any_prefix(
    tmp_path: Path, monkeypatch, src: str, dst: str, touched: str
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    patch = PATCH + prefixed(touched, src, dst)
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", patch, places, send)
    assert send.calls == [] and ledger_events(places) == []


@pytest.mark.blocking
@pytest.mark.parametrize("src, dst", PREFIXES)
def test_run_diff_sends_a_plain_patch_under_any_prefix(
    tmp_path: Path, monkeypatch, src: str, dst: str
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", prefixed("kgme/x.py", src, dst), places, send)
    assert len(send.calls) == 1


@pytest.mark.blocking
@pytest.mark.parametrize("src, dst", [("a/", "b/"), ("c/", "i/"), ("src/", "dst/")])
def test_run_diff_refuses_a_quoted_vault_path(
    tmp_path: Path, monkeypatch, src: str, dst: str
) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    patch = f'diff --git "{src}memory/notes/a b.md" "{dst}memory/notes/a b.md"\n'
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", patch, places, send)
    assert send.calls == []


@pytest.mark.blocking
def test_run_diff_refuses_a_rename_into_the_vault(tmp_path: Path, monkeypatch) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    patch = (
        "diff --git a/kgme/x.py b/memory/notes/x.md\nsimilarity index 100%\n"
        "rename from kgme/x.py\nrename to memory/notes/x.md\n"
    )
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", patch, places, send)
    assert send.calls == []


@pytest.mark.blocking
def test_run_diff_refuses_a_tier1_path_from_the_settings(tmp_path: Path, monkeypatch) -> None:
    settings = nous_settings()
    settings["paths"]["tier1_paths"] = ["docs/vault-of-michou"]
    places = write_lane(tmp_path, monkeypatch, settings)
    send = Sender()
    with pytest.raises(ValueError):
        diff_lane.run_diff(
            MODEL, "nous", "HANDOFF-0999", touching("docs/vault-of-michou/a.md"), places, send
        )
    assert send.calls == []


@pytest.mark.blocking
def test_run_diff_takes_a_path_beside_an_excluded_one(tmp_path: Path, monkeypatch) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    patch = touching("docs/memory-notes.md") + touching("kgme/memory_x.py")
    diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", patch, places, send)
    assert len(send.calls) == 1


@pytest.mark.blocking
@pytest.mark.parametrize("patch", ["", "  \n", "no git diff here\n"])
def test_run_diff_refuses_an_empty_patch(tmp_path: Path, monkeypatch, patch: str) -> None:
    places = write_lane(tmp_path, monkeypatch)
    send = Sender()
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, "nous", "HANDOFF-0999", patch, places, send)
    assert send.calls == []


@pytest.mark.blocking
@pytest.mark.parametrize("provider", ["nous", "nobody"])
def test_run_diff_refuses_a_none_model(tmp_path: Path, monkeypatch, provider: str) -> None:
    places = write_lane(tmp_path, monkeypatch, nous_settings(nous="none", nous_tier2=[]))
    send = Sender()
    with pytest.raises(ValueError):
        diff_lane.run_diff(MODEL, provider, "HANDOFF-0999", PATCH, places, send)
    assert send.calls == [] and ledger_events(places) == []


@pytest.mark.blocking
@pytest.mark.parametrize("nous_class", ["diff", "none"])
def test_read_route_refuses_a_nous_builder(nous_class: str) -> None:
    settings = nous_settings(nous=nous_class, nous_tier2=[])
    settings["models"] |= {"builder": MODEL, "builder_provider": "nous"}
    with pytest.raises(ValueError, match=nous_class):
        session.read_route("work", None, [], settings, None, None)


@pytest.mark.blocking
def test_read_route_refuses_a_model_key_on_nous_by_its_class_name() -> None:
    settings = nous_settings(nous_tier2=[])
    settings["models"] |= {"scout": MODEL, "scout_provider": "nous"}
    with pytest.raises(ValueError, match="diff"):
        session.read_route("work", None, [], settings, "scout", "uv run pytest -q tests/test_x.py")


@pytest.mark.blocking
def test_read_route_still_runs_an_anthropic_builder() -> None:
    assert session.read_route("work", None, [], nous_settings(), None, None) == "work"


@pytest.mark.blocking
def test_run_review_refuses_a_nous_reviewer_before_any_reviewer(monkeypatch, capsys) -> None:
    from kgme import config, paths, review_io, review_run

    settings = nous_settings(nous_tier2=[])
    settings["models"] |= {"reviewer": MODEL, "reviewer_provider": "nous", "arbiter": "michou"}
    started: list[str] = []
    places = SimpleNamespace(tree=REPO, root=REPO)
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(ledger, "read_worktree_refusal", lambda *a, **k: None)
    monkeypatch.setattr(cli, "read_review_workspace", lambda *a, **k: None)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(review_io, "read_staged_patch", lambda *a, **k: PATCH)
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: started.append("gate"))
    monkeypatch.setattr(review_io, "run_reviewer", lambda *a, **k: started.append("reviewer"))
    monkeypatch.setattr(review_run, "run_cycle", lambda *a, **k: started.append("cycle"))
    monkeypatch.setattr(paths, "root", lambda: REPO)
    args = cli.build_parser().parse_args(["review", "--handoff", "HANDOFF-0999"])
    assert isinstance(args, argparse.Namespace)
    assert cli.run_review(args) == 2
    assert started == []
    assert "diff" in capsys.readouterr().err


@pytest.mark.advisory
def test_lint_reports_a_listed_id_that_resolves_to_diff() -> None:
    found = toolbox.check_nous(rows_of(toolbox_text()), nous_settings(nous_privacy_mode=""))
    assert [(f.cls, f.rule) for f in found] == [("advisory", "toolbox-nous")]
    assert MODEL in found[0].message
    assert toolbox.check_nous(rows_of(toolbox_text()), nous_settings()) == []
    assert toolbox.check_nous([], {}) == []


SERVED = re.compile(r"served by \S.*? \(response \d{4}-\d{2}-\d{2}\)")
POLICY = re.compile(r"Nous policy (\d{4}-\d{2}-\d{2})")


def live_candidates(settings: dict, rows: list) -> set[str]:
    providers = settings.get("providers", {})
    models = settings.get("models", {})
    found = {str(m) for m in providers.get("nous_tier2") or [] if isinstance(m, str)}
    found |= {r.name for r in rows if r.cells["kind"] == "model"}
    for key, value in models.items():
        stem = key.removesuffix("_provider")
        if key.endswith("_provider") and value == "nous" and isinstance(models.get(stem), str):
            found.add(models[stem])
    return found


@pytest.mark.blocking
def test_live_file_every_tier2_nous_id_carries_the_full_evidence() -> None:
    settings = tomllib.loads((REPO / "kgme.toml").read_text(encoding="utf-8"))
    rows = rows_of((REPO / toolbox.REGISTRY).read_text(encoding="utf-8"))
    providers = settings.get("providers", {})
    listed = providers.get("nous_tier2") or []
    for model in sorted(live_candidates(settings, rows)):
        if classes.read_class(settings, "nous", model, rows) != "tier2":
            continue
        assert model in listed
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(providers.get("nous_privacy_mode", "")))
        matching = [r for r in rows if r.name == model and r.cells["kind"] == "model"]
        assert matching
        cell = matching[0].cells["for"]
        assert SERVED.search(cell)
        policy = POLICY.search(cell)
        assert policy and policy.group(1) == providers.get("nous_policy")
