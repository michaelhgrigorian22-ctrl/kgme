import re
from collections.abc import Iterable
from dataclasses import dataclass, replace

from kgme.checks.stale_rule import Replaced, compiled, pattern_problem

PAGE = "docs/rules.md"
TITLE = "# The rules in force"
REPLACED = "Replaced wording"
CAP = 6000
KEY = re.compile(r"[a-z][a-z0-9]*\.[a-z0-9][a-z0-9-]{0,40}")
RULE_LINE = re.compile(r"- `(?P<key>[^`]+)` (?P<text>\S.*) \((?P<source>[^()]+)\)")
REPLACED_LINE = re.compile(r"- `(?P<key>[^`]+)` `(?P<pattern>[^`]+)`")
HEADING = re.compile(r"## (?P<name>\S.*)")
MODIFIED = re.compile(r"^modified: .*$", re.MULTILINE)
HELD_TOPICS = ("his", "data", "money", "land", "review")
HELD_WORDS = re.compile(
    r"\b(providers?|nous|anthropic|openai|ollama|groq|openrouter|claude login|routes?|hosts?"
    r"|cloud|data class(es)?|tiers?|tier-?[0-3]|budgets?|dollars?|usd|spend\w*|spent|paid|pay\w*"
    r"|michou|he|his|him|approv\w*|send\w*|sent|e?mails?|buy\w*|purchas\w*|delet\w*|log-?ins?"
    r"|log in|mfa|passwords?|secrets?|(un|re)?publish\w*|(re)?publications?"
    r"|(re)?submi(t\w*|ssions?)|(counter|co-?)?sign(s|ed|ers?|ings?|atures?|ator(y|ies)|-?offs?)?"
    r")\b|\$|memory/|logs/",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Rule:
    key: str
    text: str
    source: str

    @property
    def topic(self) -> str:
        return self.key.partition(".")[0]

    def line(self) -> str:
        return f"- `{self.key}` {self.text} ({self.source})"


@dataclass(frozen=True)
class Page:
    head: str
    topics: tuple[str, ...]
    rules: tuple[Rule, ...]
    replaced: tuple[Replaced, ...]

    def rule(self, key: str) -> Rule | None:
        return next((r for r in self.rules if r.key == key), None)


def parse(text: str) -> Page:
    head: list[str] = []
    topics: list[str] = []
    rules: list[Rule] = []
    replaced: list[Replaced] = []
    section = ""
    for number, line in enumerate(text.split("\n"), start=1):
        heading = HEADING.fullmatch(line)
        if heading:
            section = heading["name"]
            if section in topics:
                raise ValueError(f"line {number}: the topic {section} stands twice")
            topics.append(section)
        elif not section:
            head.append(line)
        elif not line.strip():
            continue
        elif section == REPLACED:
            found = REPLACED_LINE.fullmatch(line)
            if found is None or pattern_problem(found["pattern"]):
                raise ValueError(f"line {number} is not a key and a pattern")
            replaced.append(Replaced(found["key"], found["pattern"]))
        else:
            found = RULE_LINE.fullmatch(line)
            if found is None or not KEY.fullmatch(found["key"]):
                raise ValueError(f"line {number} is not a key, a rule and its source")
            rule = Rule(found["key"], found["text"], found["source"])
            if rule.topic != section:
                raise ValueError(f"line {number}: {rule.key} stands under {section}")
            if any(r.key == rule.key for r in rules):
                raise ValueError(f"line {number}: {rule.key} stands twice")
            rules.append(rule)
    if not rules:
        raise ValueError("the page holds no rule")
    named = tuple(t for t in topics if t != REPLACED)
    return Page("\n".join(head).strip("\n"), named, tuple(rules), tuple(replaced))


def body(page: Page, topics: Iterable[str] = ()) -> str:
    wanted = tuple(topics) or page.topics
    unknown = [t for t in wanted if t not in page.topics]
    if unknown:
        raise ValueError(f"no topic {', '.join(unknown)}; topics: {', '.join(page.topics)}")
    parts = []
    for topic in page.topics:
        if topic in wanted:
            lines = [r.line() for r in page.rules if r.topic == topic]
            parts.append("\n".join([f"## {topic}", *lines]))
    return "\n\n".join(parts) + "\n"


def carried(page: Page, topics: Iterable[str] = ()) -> str:
    return f"{TITLE}\n\n{body(page, topics)}"


def render(page: Page) -> str:
    text = f"{page.head}\n\n{body(page)}"
    if not page.replaced:
        return text
    lines = [f"- `{item.key}` `{item.pattern}`" for item in page.replaced]
    return text + "\n".join(["", f"## {REPLACED}", *lines]) + "\n"


def is_held(key: str, *texts: str) -> bool:
    topic, _, name = key.partition(".")
    said = " ".join((name.replace("-", " "), *texts))
    return topic in HELD_TOPICS or HELD_WORDS.search(said) is not None


def text_problem(text: str) -> str:
    if not text.strip() or text != text.strip() or not text.isprintable():
        return "a rule is one printable line with no space around it"
    return ""


def set_problem(page: Page, key: str, text: str, patterns: Iterable[str]) -> str:
    patterns = tuple(patterns)
    if not KEY.fullmatch(key):
        return f"{key[:40]} is not a key; a key is topic.name in lower case"
    if key.partition(".")[0] not in page.topics:
        return f"no topic {key.partition('.')[0]}; topics: {', '.join(page.topics)}"
    if text_problem(text):
        return text_problem(text)
    old = page.rule(key)
    if old is not None and old.text == text:
        return f"{key} already says that"
    if old is not None and not patterns:
        return f"{key} replaces a rule; give the old wording with --stale"
    for pattern in patterns:
        why = pattern_problem(pattern)
        if why:
            return why
        for rule in (Rule(key, text, ""), *(r for r in page.rules if r.key != key)):
            if compiled(pattern).search(rule.text):
                return f"the pattern matches the rule in force {rule.key}: {rule.text}"
    for item in page.replaced:
        if item.key != key and compiled(item.pattern).search(text):
            return f"the rule holds wording that {item.key} replaced: {item.pattern}"
    return ""


def with_rule(page: Page, rule: Rule, patterns: Iterable[str]) -> Page:
    if page.rule(rule.key) is None:
        rules = (*page.rules, rule)
    else:
        rules = tuple(rule if r.key == rule.key else r for r in page.rules)
    kept = [
        item
        for item in page.replaced
        if item.key != rule.key or not compiled(item.pattern).search(rule.text)
    ]
    added = [Replaced(rule.key, pattern) for pattern in patterns]
    changed = replace(page, rules=rules, replaced=tuple(dict.fromkeys([*kept, *added])))
    if len(carried(changed)) > CAP:
        raise ValueError(f"the page would pass {CAP} characters; shorten a rule first")
    return changed


def with_modified(page: Page, instant: str) -> Page:
    return replace(page, head=MODIFIED.sub(f"modified: {instant}", page.head, count=1))
