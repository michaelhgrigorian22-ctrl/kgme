"""`kgme fence upgrade-wrapper`, `status` and `install` (HANDOFF-0079 §4).

Purpose: the plugin `kgme-fence` runs the hook script `~/.hermes/hooks/kgme-fence --plugin`.
A hook script written before HANDOFF-0079 ignores `--plugin` and turns every failure into a
refusal, so the plugin cannot tell "fence unavailable" from a policy block. So:
- `upgrade-wrapper` rewrites the hook script as `kgme.hermes_fence.wrapper(<its own py=>)`,
  beside it at mode 0755 and renamed over it atomically, and never opens, rewrites or moves
  the paths file beside it;
- `install [--profile <p>]` refuses while the hook is not current, and otherwise copies the
  plugin folder (the folder of `kgme/hermes_plugin/__init__.py`) into each profile's
  `plugins/kgme-fence/` and enables it there through `hermes`;
- `status` walks `hermes profile list` and, for each profile, `plugins list --plain
  --no-bundled` and `hooks list`; it fails when `kgme-fence` is not enabled, when the old shell
  hook is still configured, or when the hook is not current. It never opens `config.yaml`,
  which holds secrets: everything about a profile comes from `hermes` itself.
`install` and `upgrade-wrapper` are Michou's commands, in `KGME_REFUSED`; the conductor runs
`status` before each dispatch until HANDOFF-0085 wires it in.
The output of `hermes` is read by the pure `profile_names`, `plugin_enabled` and
`shell_hook_configured`. Each fails closed on the profile walk and the plugin: a row of
`profile list` that is neither blank, a header, a rule nor a name refuses the walk, and the
names must equal `default` plus the folders under `~/.hermes/profiles` (a listing; no file there
is opened), so a profile skipped or invented by a misread is a failure, never a pass. The
formats were not measured by the builder, who cannot read Hermes; the test fixtures are its
assumption, and a real capture replaces them when Michou takes one.
Inputs: the real home (from the password database unless injected), the hook script, the
folder names under `~/.hermes/profiles`, and a `hermes` runner (argv after `hermes` → exit
code and stdout), injected so tests can fake it.
Outputs: exit codes; one line per finding on stdout, a refusal on stderr.
Side effects: `upgrade-wrapper` writes the hook script; `install` writes under each profile's
`plugins/kgme-fence/` and runs `hermes -p <p> plugins enable kgme-fence`; `status` only reads.
"""

import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from kgme import hermes_fence as fence

HOOK_UNDER_HOME = Path(".hermes/hooks/kgme-fence")
PROFILES_UNDER_HOME = Path(".hermes/profiles")
PLUGIN_NAME = "kgme-fence"
PLUGIN_UNDER_PROFILE = Path("plugins") / PLUGIN_NAME
DEFAULT_PROFILE = "default"
UPGRADE = "uv run --frozen kgme fence upgrade-wrapper"
PROFILE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
HEADERS = {"name", "profile", "profiles"}
RULE = re.compile(r"^[\s\-─━═=+|│┃┌┐└┘├┤┬┴┼╭╮╰╯]*$")
MARKERS = "*→•>-│|┃ \t"
WORDS = re.compile(r"[\s,|:│]+")
ENABLED = {"enabled", "true", "yes", "on", "✓"}
DISABLED = {"disabled", "false", "no", "off", "✗", "not"}
SHELL_HOOK = re.compile(r"hooks/kgme-fence(?![\w.-])")

Hermes = Callable[[list[str]], tuple[int, str]]


def hook_python(text: str) -> str | None:
    """Pure: the interpreter on the hook script's `py=` line, read with `shlex`; None when the
    line is missing or is not exactly one word."""
    line = next((ln for ln in text.splitlines() if ln.startswith("py=")), None)
    if line is None:
        return None
    try:
        words = shlex.split(line[3:])
    except ValueError:
        return None
    return words[0] if len(words) == 1 else None


def wrapper_current(text: str) -> bool:
    """Pure: the hook script on disk is exactly `fence.wrapper(<its own py=>)`."""
    python = hook_python(text)
    return python is not None and text == fence.wrapper(python)


def profile_names(text: str) -> list[str] | str:
    """Pure: the profile names in `hermes profile list`'s output, the first word of each row
    once list markers and table rules are stripped; or, failing closed, the first row that is
    neither blank, a rule, a header (its first word `name`, `profile` or `profiles`, or ending
    in `:`) nor a name."""
    names = []
    for line in text.splitlines():
        words = line.strip(MARKERS).split()
        if RULE.match(line) or not words:
            continue
        first = words[0]
        if first.casefold().rstrip(":") in HEADERS or first.endswith(":"):
            continue
        if not PROFILE_NAME.match(first):
            return f"`hermes profile list` has a row this cannot read: {line.strip()!r}"
        if first not in names:
            names.append(first)
    return names


def check_profiles(names: list[str], folders: list[str]) -> str | None:
    """Pure: why the names `hermes profile list` gave differ from `default` plus the folders
    under `~/.hermes/profiles`, or None when they agree."""
    expected, got = {DEFAULT_PROFILE, *folders}, set(names)
    if got == expected:
        return None
    missing, extra = sorted(expected - got), sorted(got - expected)
    return (f"`hermes profile list` disagrees with ~/{PROFILES_UNDER_HOME}: not listed "
            f"{missing}, listed without a folder {extra}")  # fmt: skip


def plugin_enabled(text: str) -> bool:
    """Pure: `plugins list --plain` lists `kgme-fence` as enabled, and never as disabled."""
    lines = (WORDS.split(line.strip(MARKERS).casefold()) for line in text.splitlines())
    rows = [[w for w in words if w] for words in lines]
    rows = [r for r in rows if r and r[0] == PLUGIN_NAME]
    return bool(rows) and all(ENABLED & set(r) and not DISABLED & set(r) for r in rows)


def shell_hook_configured(text: str) -> bool:
    """Pure: `hooks list` still names the old shell hook command, `…/hooks/kgme-fence`."""
    return bool(SHELL_HOOK.search(text))


def profile_home(home: Path, profile: str) -> Path:
    """Pure: a profile's home: `~/.hermes` for `default`, else `~/.hermes/profiles/<p>`."""
    if profile == DEFAULT_PROFILE:
        return home / HOOK_UNDER_HOME.parts[0]
    return home / PROFILES_UNDER_HOME / profile


def read_plugin_source() -> Path:
    """Effect (reads the package location): the folder of `kgme/hermes_plugin/__init__.py`."""
    from kgme import hermes_plugin

    return Path(hermes_plugin.__file__).resolve().parent


def run_hermes(argv: list[str]) -> tuple[int, str]:
    """Effect: `hermes <argv>`; its exit code and stdout, 127 when it is missing."""
    try:
        done = subprocess.run(["hermes", *argv], capture_output=True, text=True, timeout=120,
                              check=False)  # fmt: skip
    except FileNotFoundError:
        print("kgme fence: `hermes` is not on this PATH", file=sys.stderr)
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, ""
    return done.returncode, done.stdout


def read_hook(home: Path) -> str | None:
    """Effect: the hook script's text, or None when it cannot be read."""
    try:
        return (home / HOOK_UNDER_HOME).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def sha(data: str) -> str:
    """Pure: the SHA-256 of `data` as UTF-8, in hex."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def write_atomic(path: Path, text: str) -> None:
    """Effect: `text` written beside `path` at mode 0755, then renamed over it atomically."""
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".new")
    try:
        os.fchmod(fd, 0o755)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def write_folder(source: Path, target: Path) -> None:
    """Effect: `source` copied (no `__pycache__`) to a sibling of `target`, then renamed over
    it, the old copy removed after, so no file a later version drops is left behind."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fresh = Path(tempfile.mkdtemp(dir=target.parent, prefix=f".{target.name}.", suffix=".new"))
    old = fresh.with_suffix(".old")
    try:
        shutil.copytree(source, fresh, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))  # fmt: skip
        if target.exists():
            target.rename(old)
        try:
            fresh.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)  # the previous copy back in place
            raise
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)


def run_upgrade_wrapper(home: Path) -> int:
    """Effect: the hook script rewritten as `fence.wrapper(<its py=>)`; the paths file is never
    opened. Prints the old and new SHA-256; exit 0 when done or already current."""
    hook = home / HOOK_UNDER_HOME
    text = read_hook(home)
    if text is None:
        print(f"kgme fence upgrade-wrapper: {hook} cannot be read", file=sys.stderr)
        return 1
    python = hook_python(text)
    if python is None:
        print(f"kgme fence upgrade-wrapper: {hook} has no py= line; stopping", file=sys.stderr)
        return 1
    new = fence.wrapper(python)
    if text == new:
        print(f"{hook} is already current: sha256 {sha(text)} (interpreter {python})")
        return 0
    write_atomic(hook, new)
    print(f"{hook} upgraded (interpreter {python})")
    print(f"old sha256 {sha(text)}")
    print(f"new sha256 {sha(new)}")
    return 0


def read_profile_folders(home: Path) -> list[str]:
    """Effect (lists `~/.hermes/profiles`, opens nothing in it): its folder names, hidden ones
    left out; none when it does not exist."""
    try:
        entries = list((home / PROFILES_UNDER_HOME).iterdir())
    except FileNotFoundError:
        return []
    return sorted(e.name for e in entries if e.is_dir() and not e.name.startswith("."))


def read_profiles(home: Path, hermes: Hermes) -> list[str] | str:
    """Effect (runs `hermes profile list`, lists `~/.hermes/profiles`): the profile names, or
    why the walk cannot be trusted."""
    code, out = hermes(["profile", "list"])
    if code != 0:
        return f"`hermes profile list` exited {code}"
    names = profile_names(out)
    if isinstance(names, str):
        return names
    return check_profiles(names, read_profile_folders(home)) or names


def run_profile_gaps(hermes: Hermes, profile: str) -> list[str]:
    """Effect (runs `hermes -p <p>` twice): what keeps one profile from being fenced."""
    gaps = []
    code, out = hermes(["-p", profile, "plugins", "list", "--plain", "--no-bundled"])
    if code != 0:
        gaps.append(f"`plugins list` exited {code}")
    elif not plugin_enabled(out):
        gaps.append(f"{PLUGIN_NAME} is not enabled")
    code, out = hermes(["-p", profile, "hooks", "list"])
    if code != 0:
        gaps.append(f"`hooks list` exited {code}")
    elif shell_hook_configured(out):
        gaps.append(f"the old shell hook is still configured ({HOOK_UNDER_HOME})")
    return gaps


def run_status(home: Path, hermes: Hermes) -> int:
    """Effect (reads the hook script, runs `hermes`): one line per check; exit 1 on any gap.
    Never opens `config.yaml`."""
    failed = False
    text = read_hook(home)
    if text is None or not wrapper_current(text):
        print(f"hook: {home / HOOK_UNDER_HOME} is not current; run `{UPGRADE}`")
        failed = True
    else:
        print(f"hook: {home / HOOK_UNDER_HOME} is current")
    profiles = read_profiles(home, hermes)
    if isinstance(profiles, str):
        print(f"profiles: {profiles}")
        return 1
    for profile in profiles:
        gaps = run_profile_gaps(hermes, profile)
        print(f"profile {profile}: " + ("; ".join(gaps) if gaps else "fenced"))
        failed = failed or bool(gaps)
    return 1 if failed else 0


def run_install(home: Path, hermes: Hermes, profile: str | None) -> int:
    """Effect: the plugin folder copied into `plugins/kgme-fence/` of one profile or each, and
    enabled; refused before anything is copied while the hook script is not current."""
    text = read_hook(home)
    if text is None or not wrapper_current(text):
        print(f"kgme fence install: {home / HOOK_UNDER_HOME} is not current; run `{UPGRADE}` "
              "first. Nothing was copied.", file=sys.stderr)  # fmt: skip
        return 1
    profiles = read_profiles(home, hermes)
    if isinstance(profiles, str):
        print(f"kgme fence install: {profiles}", file=sys.stderr)
        return 1
    if profile is not None:
        if profile not in profiles:
            print(f"kgme fence install: no profile {profile!r} in {profiles}", file=sys.stderr)
            return 1
        profiles = [profile]
    absent = [p for p in profiles if not profile_home(home, p).is_dir()]
    if absent:
        print(f"kgme fence install: no profile folder for {absent}; nothing was copied",
              file=sys.stderr)  # fmt: skip
        return 1
    source = read_plugin_source()
    failed = False
    for name in profiles:
        target = profile_home(home, name) / PLUGIN_UNDER_PROFILE
        write_folder(source, target)
        code, _ = hermes(["-p", name, "plugins", "enable", PLUGIN_NAME])
        print(f"profile {name}: copied to {target}; enable exited {code}")
        failed = failed or code != 0
    return 1 if failed else 0


def run_fence(action: str, profile: str | None = None, home: Path | None = None,
              hermes: Hermes = run_hermes) -> int:  # fmt: skip
    """Effect: `kgme fence <action>` under the real home."""
    home = Path(fence.read_home()) if home is None else home
    if action == "upgrade-wrapper":
        return run_upgrade_wrapper(home)
    if action == "install":
        return run_install(home, hermes, profile)
    return run_status(home, hermes)
