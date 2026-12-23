import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from kgme import events, ledger, paths, picker

CALL_TIMEOUT_SECONDS = 300
QUERY = (
    "select m.session_id, s.source, s.cwd, m.role, m.content, m.tool_calls, "
    "m._compressed_summary, m.display_kind from messages m join sessions s "
    "on s.id = m.session_id where s.source in ({sources}) and s.cwd in ({cwds}) order by m.id"
)


def read_db_rows(db: Path, cwds: list[str], tag: str) -> list[dict]:
    con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)
    try:
        sql = QUERY.format(
            sources=", ".join("?" * len(picker.SOURCES)), cwds=", ".join("?" * len(cwds))
        )
        found = con.execute(sql, (*picker.SOURCES, *cwds)).fetchall()
    finally:
        con.close()
    return [
        {
            "session": f"{tag}:{r[0]}",
            "source": r[1],
            "cwd": r[2],
            "role": r[3],
            "content": r[4] or "",
            "tool_calls": r[5],
            "compressed": bool(r[6]),
            "display_kind": r[7],
        }
        for r in found
    ]


def read_turns(dbs: list[Path], cwds: list[str], size: int) -> tuple[list[dict], dict]:
    rows = []
    for i, db in enumerate(dbs):
        rows.extend(read_db_rows(db, cwds, str(i)))
    turns, counts = picker.select(rows, size)
    for cwd in cwds:
        counts.setdefault(cwd, picker.blank_counts())
    return turns, counts


def read_folder(base: Path, settings: dict) -> Path:
    return paths.scratch_dir(settings, ledger.read_record_root(base)) / "picker"


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def read_rows(base: Path, settings: dict) -> list[dict]:
    return read_jsonl(read_folder(base, settings) / "rows.jsonl")


def read_labels(base: Path, settings: dict) -> dict[str, str]:
    return {r["key"]: r["label"] for r in read_jsonl(read_folder(base, settings) / "labels.jsonl")}


def write_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_event(base: Path, settings: dict, key: str, summary: str, failed: bool) -> None:
    event = events.make_event(
        source="kgme",
        actor="picker",
        kind="outcome",
        status="error" if failed else "ok",
        class_="transient" if failed else None,
        job="picker",
        key=key,
        summary=events.clip(summary),
    )
    ledger.append(event, ledger.read_base_dirs(settings, base))


def run_claude(model: str, system: str, prompt: str) -> str:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("CLAUDE", "KGME_LOOP")) and k != "ANTHROPIC_API_KEY"
    }
    with tempfile.TemporaryDirectory(prefix="kgme-picker-") as folder:
        try:
            done = subprocess.run(
                picker.call_argv(model, system),
                input=prompt,
                capture_output=True,
                text=True,
                cwd=folder,
                env=env,
                timeout=CALL_TIMEOUT_SECONDS,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError) as error:
            print(f"kgme picker: claude -p for {model} did not run: {error}", file=sys.stderr)
            return ""
    if done.returncode != 0:
        first = (done.stderr or done.stdout or "").strip().splitlines()[:1]
        print(
            f"kgme picker: claude -p for {model} exited {done.returncode}: "
            f"{first[0] if first else '(no output)'}",
            file=sys.stderr,
        )
        return ""
    return picker.reply_text(done.stdout)


def run_replay(
    base: Path,
    settings: dict,
    args: argparse.Namespace,
    call: Callable[[str, str, str], str] = run_claude,
) -> int:
    dbs = [Path(d).expanduser() for d in args.db]
    missing = [str(d) for d in dbs if not d.is_file()]
    if missing:
        print(f"kgme picker replay: no database at {', '.join(missing)}", file=sys.stderr)
        return 2
    cwds = [os.path.expanduser(c).rstrip("/") or "/" for c in args.cwd]
    turns, counts = read_turns(dbs, cwds, args.context)
    rows_path = read_folder(base, settings) / "rows.jsonl"
    done = {r["key"] for r in read_jsonl(rows_path)}
    skipped = sum(t["key"] in done for t in turns)
    turns = [t for t in turns if t["key"] not in done]
    if args.limit is not None:
        turns = turns[: max(0, args.limit)]
    if args.dry_run:
        print("\n".join(picker.count_lines(counts)))
        print(f"would replay {len(turns)} prompt(s), {skipped} done before; no model called")
        return 0
    new = failed = calls = passes = 0
    for turn in turns:
        if failed >= 2 and new == 0:
            print("kgme picker replay: the first two prompts failed; stopping", file=sys.stderr)
            break
        calls += 1
        answer = call(args.model, picker.ANSWER_SYSTEM, picker.answer_prompt(turn))
        if not answer:
            failed += 1
            continue
        calls += 1
        verdict = picker.parse_verdict(
            call(args.grader, picker.GRADER_SYSTEM, picker.grade_prompt(turn, answer))
        )
        if verdict is None:
            failed += 1
            continue
        row = dict(turn, answer=answer, model=args.model, grader=args.grader)
        row["verdict"], row["reason"] = verdict
        write_jsonl(rows_path, row)
        new += 1
        passes += verdict[0] == "pass"
    summary = (
        f"picker replay: {len(turns)} prompt(s), {new} new, {skipped} done before, "
        f"{failed} failed, {calls} call(s), {passes} pass; "
        f"answer {args.model}, grade {args.grader}"
    )
    write_event(base, settings, "picker:replay", summary, failed > 0)
    print(summary)
    return 1 if failed else 0


def run_label(
    base: Path, settings: dict, args: argparse.Namespace, ask: Callable[[str], str] = input
) -> int:
    labels = read_labels(base, settings)
    pending = sorted(
        (r for r in read_rows(base, settings) if r["key"] not in labels), key=lambda r: r["key"]
    )
    pending = pending[: max(0, args.count - len(labels))]
    path = read_folder(base, settings) / "labels.jsonl"
    recorded = 0
    for i, row in enumerate(pending, start=1):
        print(f"\n--- {i}/{len(pending)} ---")
        print(f"context:\n{row['context'] or '(none)'}\n")
        print(f"message:\n{row['prompt']}\n")
        print(f"answer ({row['model']}):\n{row['answer']}\n")
        choice = ""
        while choice not in ("p", "f", "s", "q"):
            try:
                choice = ask("pass or fail? [p/f, s skip, q quit] ").strip().lower()[:1]
            except EOFError:
                choice = "q"
        if choice == "q":
            break
        if choice == "s":
            continue
        label = "pass" if choice == "p" else "fail"
        write_jsonl(path, {"key": row["key"], "label": label, "ts": events.now_iso()})
        recorded += 1
    total = len(labels) + recorded
    summary = f"picker label: {recorded} recorded, {total} labelled in all"
    write_event(base, settings, "picker:label", summary, False)
    print(summary)
    return 0


def run_fit(base: Path, settings: dict, args: argparse.Namespace) -> int:
    rows = read_rows(base, settings)
    if not rows:
        print("kgme picker fit: no replayed rows yet; run kgme picker replay", file=sys.stderr)
        return 1
    result = picker.fit(rows, read_labels(base, settings))
    lines = picker.fit_lines(result)
    print("\n".join(lines))
    summary = (
        f"picker fit: {result['n']} rows, {result['passes']} pass, "
        f"agree {result['agree']}/{result['labelled']}, auc {result['auc']:.3f}, "
        f"cheap share {result['cheap_share']:.3f}"
    )
    write_event(base, settings, "picker:fit", summary, False)
    return 0
