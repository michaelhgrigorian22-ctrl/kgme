import argparse
import hashlib
import json
import math
import re

ANSWER_MODEL = "claude-haiku-4-5-20251001"
GRADER_MODEL = "claude-opus-5-6"
SOURCES = ("local", "gui", "telegram")
CONTEXT_CHARS = 2000
LABEL_COUNT = 30
TARGET = 0.95
MIN_CHEAP = 20
BUCKETS = 512
WORD = re.compile(r"\w+")
OBJECT = re.compile(r"\{[^{}]*\}")
ANSWER_SYSTEM = (
    "You are answering one message from Michou's conversation with his personal assistant. "
    "Answer it directly in plain text, as the assistant would. You have no tools and no files."
)
GRADER_SYSTEM = (
    "You grade one assistant answer to one message. Pass it when a careful expert assistant "
    "would accept the answer as it stands for this message, without redoing it; fail it when "
    "it is wrong, misses what was asked, or needed tools or files it did not have. Reply with "
    'one JSON object and nothing else: {"verdict": "pass" or "fail", "reason": "<one line>"}.'
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kgme picker")
    sub = parser.add_subparsers(dest="action", required=True)
    replay = sub.add_parser("replay")
    replay.add_argument("--db", action="append", required=True)
    replay.add_argument("--cwd", action="append", required=True)
    replay.add_argument("--limit", type=int, default=None)
    replay.add_argument("--dry-run", action="store_true")
    replay.add_argument("--model", default=ANSWER_MODEL)
    replay.add_argument("--grader", default=GRADER_MODEL)
    replay.add_argument("--context", type=int, default=CONTEXT_CHARS)
    replay.add_argument("--base")
    label = sub.add_parser("label")
    label.add_argument("--count", type=int, default=LABEL_COUNT)
    label.add_argument("--base")
    fitting = sub.add_parser("fit")
    fitting.add_argument("--base")
    return parser


def prompt_key(text: str) -> str:
    return hashlib.sha256(text.strip().encode()).hexdigest()[:16]


def used_tools(row: dict) -> bool:
    calls = (row["tool_calls"] or "").strip()
    return row["role"] == "tool" or calls not in ("", "[]", "null")


def is_prompt(row: dict) -> bool:
    return (
        row["role"] == "user"
        and not row["compressed"]
        and row["display_kind"] is None
        and bool((row["content"] or "").strip())
    )


def cut_context(before: list[dict], size: int) -> str:
    lines = [
        f"{r['role']}: {r['content'].strip()}"
        for r in before
        if r["role"] in ("user", "assistant")
        and r["display_kind"] is None
        and (r["content"] or "").strip()
    ]
    text = "\n".join(lines)
    return text[-size:] if size > 0 else ""


def blank_counts() -> dict:
    return {"user": 0, "tool": 0, "unanswered": 0, "duplicate": 0, "kept": 0}


def select(rows: list[dict], size: int) -> tuple[list[dict], dict]:
    sessions: dict[str, list[dict]] = {}
    for row in rows:
        sessions.setdefault(row["session"], []).append(row)
    turns, counts, seen = [], {}, set()
    for session, messages in sessions.items():
        position = 0
        for i, row in enumerate(messages):
            if not is_prompt(row):
                continue
            tally = counts.setdefault(row["cwd"], blank_counts())
            tally["user"] += 1
            after = []
            for later in messages[i + 1 :]:
                if later["role"] == "user":
                    break
                after.append(later)
            position += 1
            if any(used_tools(r) for r in after):
                tally["tool"] += 1
                continue
            if not any(r["role"] == "assistant" and (r["content"] or "").strip() for r in after):
                tally["unanswered"] += 1
                continue
            key = prompt_key(row["content"])
            if key in seen:
                tally["duplicate"] += 1
                continue
            seen.add(key)
            tally["kept"] += 1
            turns.append(
                {
                    "key": key,
                    "session": session,
                    "source": row["source"],
                    "cwd": row["cwd"],
                    "position": position - 1,
                    "prompt": row["content"].strip(),
                    "context": cut_context(messages[:i], size),
                }
            )
    return turns, counts


def count_lines(counts: dict) -> list[str]:
    lines = []
    for cwd in sorted(counts):
        c = counts[cwd]
        lines.append(
            f"{cwd}: user {c['user']}, tool {c['tool']}, unanswered {c['unanswered']}, "
            f"duplicate {c['duplicate']}, kept {c['kept']}"
        )
    kept = sum(c["kept"] for c in counts.values())
    lines.append(f"total: kept {kept} in {len(counts)} folder(s)")
    return lines


def answer_prompt(turn: dict) -> str:
    context = turn["context"] or "(none)"
    return f"Conversation so far, cut:\n{context}\n\nMessage to answer:\n{turn['prompt']}\n"


def grade_prompt(turn: dict, answer: str) -> str:
    return answer_prompt(turn) + f"\nAnswer to grade:\n{answer}\n"


def call_argv(model: str, system: str) -> list[str]:
    return [
        "claude",
        "-p",
        "--safe-mode",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--max-turns",
        "1",
        "--output-format",
        "json",
        "--system-prompt",
        system,
        "--model",
        model,
        "--tools",
        "",
    ]


def reply_text(stdout: str) -> str:
    try:
        data = json.loads(stdout)
    except ValueError:
        return ""
    if not isinstance(data, dict) or data.get("is_error"):
        return ""
    result = data.get("result")
    return result.strip() if isinstance(result, str) else ""


def parse_verdict(text: str) -> tuple[str, str] | None:
    for raw in [text.strip(), *reversed(OBJECT.findall(text))]:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        verdict = str(data.get("verdict", "")).strip().lower()
        reason = data.get("reason")
        if verdict in ("pass", "fail") and isinstance(reason, str) and reason.strip():
            return verdict, " ".join(reason.split())
    return None


def features(row: dict) -> dict[int, float]:
    found: dict[int, float] = {0: 1.0}
    for word in WORD.findall(row["prompt"].lower()):
        bucket = int(hashlib.sha256(word.encode()).hexdigest()[:8], 16) % BUCKETS
        found[4 + bucket] = 1.0
    found[1] = math.log1p(len(row["prompt"])) / 6
    found[2] = math.log1p(len(row.get("context", ""))) / 8
    found[3] = math.log1p(row.get("position", 0)) / 3
    return found


def train(xs: list[dict], ys: list[int], l2: float = 0.01, epochs: int = 150) -> dict:
    weights: dict[int, float] = {}
    if not xs:
        return weights
    rate = 0.5
    for _ in range(epochs):
        grad: dict[int, float] = {}
        for x, y in zip(xs, ys, strict=True):
            error = predict(weights, x) - y
            for k, v in x.items():
                grad[k] = grad.get(k, 0.0) + error * v
        for k, g in grad.items():
            w = weights.get(k, 0.0)
            weights[k] = w - rate * (g / len(xs) + (l2 * w if k else 0.0))
    return weights


def predict(weights: dict, x: dict) -> float:
    z = sum(weights.get(k, 0.0) * v for k, v in x.items())
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def held_out(rows: list[dict]) -> list[float]:
    groups = [r["session"] for r in rows]
    if len(set(groups)) < 2:
        groups = [r["key"] for r in rows]
    xs = [features(r) for r in rows]
    ys = [int(r["verdict"] == "pass") for r in rows]
    scores = [0.0] * len(rows)
    for group in dict.fromkeys(groups):
        inside = [i for i, g in enumerate(groups) if g != group]
        weights = train([xs[i] for i in inside], [ys[i] for i in inside])
        for i, g in enumerate(groups):
            if g == group:
                scores[i] = predict(weights, xs[i])
    return scores


def auc(scores: list[float], ys: list[int]) -> float:
    good = [s for s, y in zip(scores, ys, strict=True) if y]
    bad = [s for s, y in zip(scores, ys, strict=True) if not y]
    if not good or not bad:
        return 0.5
    wins = sum(1.0 if g > b else 0.5 if g == b else 0.0 for g in good for b in bad)
    return wins / (len(good) * len(bad))


def cheap_cut(scores: list[float], ys: list[int]) -> tuple[int, int]:
    if ys and sum(ys) / len(ys) >= TARGET:
        return len(ys), sum(ys)
    ranked = sorted(zip(scores, ys, strict=True), key=lambda p: -p[0])
    best, best_passes, passes = 0, 0, 0
    for k, (_, y) in enumerate(ranked, start=1):
        passes += y
        if k >= MIN_CHEAP and passes / k >= TARGET:
            best, best_passes = k, passes
    return best, best_passes


def wilson(passes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = passes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def fit(rows: list[dict], labels: dict[str, str]) -> dict:
    ys = [int(r["verdict"] == "pass") for r in rows]
    scores = held_out(rows)
    low, high = wilson(sum(ys), len(ys))
    labelled = [r for r in rows if r["key"] in labels]
    cut, cut_passes = cheap_cut(scores, ys)
    return {
        "n": len(rows),
        "passes": sum(ys),
        "low": low,
        "high": high,
        "auc": auc(scores, ys),
        "cheap_share": cut / len(ys) if ys else 0.0,
        "cut": cut,
        "cut_passes": cut_passes,
        "cut_low": wilson(cut_passes, cut)[0],
        "labelled": len(labelled),
        "agree": sum(labels[r["key"]] == r["verdict"] for r in labelled),
    }


def fit_lines(result: dict) -> list[str]:
    n = result["n"]
    rate = result["passes"] / n if n else 0.0
    return [
        f"pass rate: {result['passes']}/{n} = {rate:.1%} "
        f"(95% interval {result['low']:.1%} to {result['high']:.1%})",
        f"grader agrees with Michou: {result['agree']}/{result['labelled']}",
        f"held-out AUC: {result['auc']:.3f} (gain over chance {result['auc'] - 0.5:+.3f})",
        f"share sent cheap at {TARGET:.0%} passing: {result['cheap_share']:.1%} "
        f"(cut passes {result['cut_passes']}/{result['cut']}, "
        f"lower bound {result['cut_low']:.1%})",
    ]
