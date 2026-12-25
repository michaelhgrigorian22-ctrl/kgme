import re

from kgme import classes, diff_lane, nous_send, review_io, review_parse
from kgme.review_io import Places

LEAD = (
    "\n\n# The review rules\n\n"
    "These rules replace the answer form named at the top. Where they name a file to read, you"
    " have only the handoff above and the patch below: judge from those two, and raise no"
    " finding because you could not read or run something.\n\n"
)
PATCH_HEAD = "\n\n# The patch\n\n"
RULE_LINE = re.compile(r"\|[\s:|-]+")


class UnreadableReply(ValueError):
    pass


def build_rules(template: str, handoff_id: str, patch_text: str) -> str:
    fields = {
        "HANDOFF": handoff_id,
        "HANDOFF_PATH": "the handoff above",
        "CYCLE": "1",
        "PATCH_PATH": "the patch below",
        "SHA": review_io.sha256_text(patch_text)[:16],
        "PRIOR_FINDINGS": "(none recorded)",
        "DISPOSITIONS": "(first cycle; none)",
    }
    return LEAD + review_io.render_prompt(template, fields).strip() + PATCH_HEAD


def count_rows(markdown: str) -> int:
    section = review_parse.section(markdown, "Findings") or ""
    lines = [line.strip() for line in section.splitlines()]
    return sum(
        line.startswith("|")
        and not RULE_LINE.fullmatch(line)
        and not review_parse.TABLE_HEADER.match(line)
        for line in lines
    )


def parse_reply(text: str) -> review_parse.Parsed:
    parsed = review_parse.parse_review(text)
    if not parsed.parseable:
        raise UnreadableReply(f"the reply is not a review: {parsed.problem}")
    if review_parse.unclassed(parsed.findings):
        raise UnreadableReply("the reply has a finding without a class")
    if count_rows(text) != len(parsed.findings):
        raise UnreadableReply("the reply has a table row that is not a finding")
    return parsed


def send_checked(model: str, text: str) -> str:
    reply = nous_send.send(model, text)
    parse_reply(reply)
    return reply


def review(
    model: str, handoff_id: str, patch_text: str, places: Places
) -> tuple[review_parse.Parsed, str]:
    if not patch_text.startswith("diff --git "):
        raise ValueError("the patch does not start with a `diff --git` line; nothing is sent")
    rules = build_rules(review_io.read_text(places.prompt_path), handoff_id, patch_text)
    reply = diff_lane.run_diff(
        model, classes.NOUS, handoff_id, rules + patch_text, places, send_checked
    )
    return parse_reply(reply), reply
