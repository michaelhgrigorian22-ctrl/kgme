import contextlib
import json
import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path

from kgme import classes, config, events

PROFILE = "kgme-conductor"
TIMEOUT_SECONDS = 600
QUERY_FILE = "query.md"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]*")
SESSION_LINES = (
    re.compile(r"Session:\s+[A-Za-z0-9_-]+"),
    re.compile(r"session_id:\s+[A-Za-z0-9_-]+"),
)


def check_name(what: str, value: object) -> str:
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"the {what} is not a plain name; nothing is sent")
    return value


def build_argv(profile: str, model: str, query: Path) -> list[str]:
    return [
        "hermes", "-p", check_name("profile", profile), "chat", "--oneshot", "--safe-mode",
        "--format", "stream-json", "--max-turns", "1", "--source", "tool",
        "--provider", classes.NOUS, "-m", check_name("model", model), "-t", "",
        "--query-file", str(query),
    ]  # fmt: skip


def squeeze(text: str) -> str:
    return "".join(text.split())


def parse_line(number: int, line: str) -> dict:
    try:
        found = json.loads(line)
    except ValueError:
        raise ValueError(f"line {number} of the stream is of no known form") from None
    if not isinstance(found, dict) or found.get("type") not in ("system", "text", "result"):
        raise ValueError(f"line {number} of the stream is of another type")
    return found


def parse_stream(stdout: str, model: str) -> str:
    objects: list[dict] = []
    waiting = list(SESSION_LINES)
    for number, line in enumerate(stdout.split("\n"), start=1):
        if not line.strip():
            continue
        plain = next((p for p in waiting if p.fullmatch(line)), None)
        if plain is not None:
            waiting.remove(plain)
            continue
        objects.append(parse_line(number, line))
    kinds = [o["type"] for o in objects]
    if len(kinds) < 3 or kinds != ["system", *["text"] * (len(kinds) - 2), "result"]:
        raise ValueError("the stream is not one system line, its text and one result line")
    first, *parts, last = objects
    if first.get("subtype") != "init" or first.get("model") != model:
        raise ValueError("the system line does not name the model asked for")
    if type(last.get("exit_code")) is not int or last["exit_code"] != 0:
        raise ValueError("the result line has no exit code 0")
    texts = [p.get("text") for p in parts]
    reply = last.get("text")
    if not all(isinstance(t, str) for t in [*texts, reply]) or not reply.strip():
        raise ValueError("the stream has a text or result line without text")
    if squeeze("".join(texts)) != squeeze(reply):
        raise ValueError("the result line differs from the text lines")
    return reply


def run_hermes(argv: list[str], folder: Path) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "KGME_LOOP"))}
    with subprocess.Popen(
        argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=folder, env=env, start_new_session=True,
    ) as process:  # fmt: skip
        try:
            out, err = process.communicate(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            raise TimeoutError(f"hermes timed out after {TIMEOUT_SECONDS} seconds") from None
        finally:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)
    if process.returncode != 0:
        sign = events.TRANSIENT_SIGNS.search(err.decode("utf-8", "replace"))
        about = f" ({sign.group(0)})" if sign else ""
        raise RuntimeError(f"hermes exited {process.returncode}{about}")
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("the stream is not UTF-8") from None


def read_temp_base() -> Path:
    base = Path(tempfile.gettempdir()).resolve()
    if any((place / ".git").exists() for place in (base, *base.parents)):
        raise ValueError("the temporary folder is inside a repository; nothing is sent")
    return base


def send(model: str, text: str) -> str:
    check_name("model", model)
    profile = config.read_config().get("providers", {}).get("nous_profile", PROFILE)
    with tempfile.TemporaryDirectory(prefix="kgme-nous-", dir=read_temp_base()) as name:
        folder = Path(name)
        query = folder / QUERY_FILE
        argv = build_argv(profile, model, query)
        query.write_bytes(text.encode("utf-8"))
        return parse_stream(run_hermes(argv, folder), model)
