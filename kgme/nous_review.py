import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from kgme import cheap, classes, config, diff_lane, nous_send, review_io, review_parse
from kgme.review_io import Places
from kgme.sync_git import run_git

LEAD = (
    "\n\n# The review rules\n\n"
    "These rules replace the answer form named at the top. Where they name a file to read, you"
    " have only the handoff above and the patch below: judge from those two, and raise no"
    " finding because you could not read or run something.\n\n"
)
PATCH_HEAD = "\n\n# The patch\n\n"
TASK = (
    "The patch is the task `$TASK` of that handoff: raise no finding because it leaves out a"
    " part that is another task's.\n\n"
)
RULE_LINE = re.compile(r"[\s:|-]+")
LOOSE_FINDING = re.compile(r"\W*F\d+\b")
SENT_CLASSES = (classes.DIFF, classes.CODE, classes.TIER2)
KEPT_ROOT = re.compile(r"(?:memory|logs)/", re.IGNORECASE)
JOINED = re.compile(r"[\"']\s*[/,]\s*[\"']")
SLASHES = re.compile(r"/(?:\.?/)+")
LONGEST_NAME = 400
UNCHECKED = "the names under memory/ and logs/ could not be checked"


class UnreadableReply(ValueError):
    pass


@dataclass(frozen=True)
class Asked:
    cycle: int = 1
    prior: str = ""
    dispositions: str = ""


def build_rules(
    template: str, handoff_id: str, patch_text: str, asked: Asked | None = None, task: str = ""
) -> str:
    asked = asked or Asked()
    fields = {
        "HANDOFF": handoff_id,
        "HANDOFF_PATH": "the handoff above",
        "CYCLE": str(asked.cycle),
        "PATCH_PATH": "the patch below",
        "SHA": review_io.sha256_text(patch_text)[:16],
        "PRIOR_FINDINGS": asked.prior or "(none recorded)",
        "DISPOSITIONS": asked.dispositions.strip() or "(first cycle; none)",
    }
    lead = LEAD + (TASK.replace("$TASK", task) if task else "")
    return lead + review_io.render_prompt(template, fields).strip() + PATCH_HEAD


def count_rows(markdown: str) -> int:
    section = review_parse.section(markdown, "Findings") or ""
    lines = [line.strip() for line in section.splitlines()]
    return sum(
        ("|" in line or LOOSE_FINDING.match(line) is not None)
        and not RULE_LINE.fullmatch(line)
        and not review_parse.TABLE_HEADER.match(line)
        for line in lines
    )


def check_sections(text: str) -> None:
    names = [found["name"].strip() for found in review_parse.HEADER_LINE.finditer(text)]
    if names.count("Findings") > 1 or names.count("Verdict") > 1:
        raise UnreadableReply("the reply has two sections of one name")
    said = review_parse.VERDICT_WORD.findall(review_parse.section(text, "Verdict") or "")
    if len(set(said)) > 1:
        raise UnreadableReply("the reply names both verdicts")
    inside = review_parse.open_blocking(review_parse.parse_findings(text))
    if len(review_parse.open_blocking(review_parse.parse_rows(text))) > len(inside):
        raise UnreadableReply("the reply has a blocking row outside its findings")


def parse_reply(text: str) -> review_parse.Parsed:
    parsed = review_parse.parse_review(text)
    if not parsed.parseable:
        raise UnreadableReply(f"the reply is not a review: {parsed.problem}")
    if review_parse.unclassed(parsed.findings):
        raise UnreadableReply("the reply has a finding without a class")
    if count_rows(text) != len(parsed.findings):
        raise UnreadableReply("the reply has a table row that is not a finding")
    check_sections(text)
    return parsed


def name_starts(text: str) -> list[str]:
    plain = SLASHES.sub("/", JOINED.sub("/", text))
    found: dict[str, None] = {}
    for line in [*text.splitlines(), *plain.splitlines()]:
        for start in KEPT_ROOT.finditer(line):
            found[line[start.start() : start.start() + LONGEST_NAME]] = None
    return list(found)


def read_gone(root: Path, starts: list[str]) -> str:
    if not starts:
        return ""
    listed = ["log", "--all", "--no-renames", "--name-only", "--format=", "-z", "--"]
    try:
        done = run_git([*listed, *cheap.EXCLUDED], root, check=False)
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return UNCHECKED
    if done.returncode != 0:
        return UNCHECKED
    folded = [start.casefold() for start in starts]
    for name in {found.strip("\n") for found in done.stdout.split("\0")} - {""}:
        if any(start.startswith(name.casefold()) for start in folded):
            return f"{name} was a kept file"
    return ""


def read_kept_name(text: str, places: Places) -> str:
    roots = {str(places.root), str(places.tree)}
    starts = name_starts(text)
    for start in starts:
        for size in range(1, len(start) + 1):
            if any(os.path.isfile(f"{root}/{start[:size]}") for root in roots):
                return f"{start[:size]} is a kept file"
    return read_gone(places.root, starts)


def check_text(handoff_id: str, rules: str, patch_text: str, places: Places) -> str:
    if not patch_text.startswith("diff --git "):
        raise ValueError("the patch does not start with a `diff --git` line; nothing is sent")
    settings = config.read_config()
    handoff_text = diff_lane.read_handoff(handoff_id, places)
    excluded = [*cheap.EXCLUDED, *diff_lane.tier1_prefixes(settings, places.root)]
    diff_lane.check_patch(rules + patch_text, excluded)
    text = diff_lane.build_input(diff_lane.INSTRUCTION, handoff_text, rules + patch_text)
    kept = read_kept_name(text, places)
    if kept:
        raise ValueError(f"{kept}, and memory/ and logs/ are never sent; nothing is sent")
    return text


def check_model(model: str, places: Places) -> None:
    nous_send.check_name("model", model)
    rows = cheap.read_registry_rows(places.root)
    found = classes.read_class(config.read_config(), classes.NOUS, model, rows)
    if found not in SENT_CLASSES:
        raise ValueError(f"{model} on {classes.NOUS} is of class {found}; nothing is sent")


def read_rules(unit: str, patch_text: str, places: Places, asked: Asked) -> str:
    handoff_id, _, task = unit.partition(":")
    template = review_io.read_text(places.prompt_path)
    return build_rules(template, handoff_id, patch_text, asked, task)


def read_text_to_send(
    model: str, unit: str, patch_text: str, places: Places, asked: Asked | None = None
) -> str:
    check_model(model, places)
    rules = read_rules(unit, patch_text, places, asked or Asked())
    return check_text(unit.partition(":")[0], rules, patch_text, places)


def send_checked(model: str, text: str) -> str:
    reply = nous_send.send(model, text)
    parse_reply(reply)
    return reply


def review(
    model: str,
    unit: str,
    patch_text: str,
    places: Places,
    asked: Asked | None = None,
    send: Callable[[str, str], str] = send_checked,
) -> tuple[review_parse.Parsed, str]:
    asked = asked or Asked()
    read_text_to_send(model, unit, patch_text, places, asked)
    rules = read_rules(unit, patch_text, places, asked)
    reply = diff_lane.run_diff(
        model, classes.NOUS, unit.partition(":")[0], rules + patch_text, places, send
    )
    return parse_reply(reply), reply


def run_attempt(
    model: str, unit: str, patch_text: str, places: Places, asked: Asked
) -> tuple[int, str, str]:
    stream = review_io.unit_file(places.scratch, unit, "-out.jsonl")
    review_io.write_text(stream, "")
    try:
        _, reply = review(model, unit, patch_text, places, asked)
    except Exception as error:
        return 1, "", f"{type(error).__name__}: {error}"
    review_io.write_text(stream, reply)
    return 0, reply, ""
