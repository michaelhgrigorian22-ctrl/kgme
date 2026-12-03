"""`kgme fence upgrade-wrapper`, `status` and `install` (HANDOFF-0079 §4, task install).

Purpose: the plugin runs `~/.hermes/hooks/kgme-fence --plugin`, which only the upgraded hook
script understands; a legacy hook treats `--plugin` as the shell hook and turns every failure
into a refusal the plugin cannot tell from a policy block. So `install` refuses until the hook
is current, `upgrade-wrapper` rewrites it in place keeping its interpreter and never touching
the paths file, and `status` checks every profile through `hermes`, never `config.yaml`.
Inputs: a temporary home whose hook is the legacy wrapper (the text `kgme/hermes_fence.py`
wrote on `main` before HANDOFF-0079, pinned below), a `.paths` file beside it, and a fake
`hermes` runner that keeps each profile's plugins and shell hooks in memory.
Outputs: pytest assertions.
Side effects: files under `tmp_path`; the upgraded hook runs once as a subprocess.
"""

import builtins
import hashlib
import io
import shlex
import subprocess
from pathlib import Path

import pytest
from fencetools import make_home, run

from kgme import cli
from kgme import hermes_fence as fence
from kgme import hermes_fence_install as install

# `kgme.hermes_fence.wrapper` on `main` before HANDOFF-0079 (its lines 163-176), pinned.
LEGACY = (
    "#!/bin/sh\n"
    "# kgme-fence: Hermes's pre_tool_call hook inside ~/Projects/KGME (HANDOFF-0073).\n"
    "# Written by `python -m kgme.hermes_fence --print-wrapper`; it fails closed.\n"
    "py={py}\n"
    'if [ ! -x "$py" ]; then echo "kgme-fence: $py is missing; refusing" >&2; exit 2; fi\n'
    '"$py" -I -m kgme.hermes_fence\n'
    'if [ "$?" -eq 0 ]; then exit 0; fi\n'
    "exit 2\n"
)
PATHS_TEXT = "uv=/opt/bin/uv\ngit=/usr/bin/git\n"


class FakeHermes:
    """A stand-in for the `hermes` command: profiles, their plugins, their shell hooks. Its
    output formats are the builder's assumption, not a capture (the builder cannot run Hermes);
    `test_the_profile_walk_fails_closed` holds that a format read wrongly fails, never passes."""

    def __init__(self, hook: Path, profiles: tuple[str, ...] = ("default", "kgme-conductor")):
        self.hook = hook
        self.profiles = list(profiles)
        self.enabled: dict[str, bool] = {p: False for p in profiles}
        self.shell_hooks: dict[str, list[str]] = {p: [] for p in profiles}
        self.calls: list[list[str]] = []

    def __call__(self, argv: list[str]) -> tuple[int, str]:
        self.calls.append(argv)
        if argv == ["profile", "list"]:
            rows = "".join(f"  {p}   claude-opus   0 skills\n" for p in self.profiles)
            return 0, f"Profiles:\n{rows}"
        assert argv[0] == "-p" and argv[1] in self.profiles, argv
        profile, rest = argv[1], argv[2:]
        if rest == ["plugins", "list", "--plain", "--no-bundled"]:
            state = "enabled" if self.enabled[profile] else "disabled"
            return 0, f"agent-importers\tenabled\nkgme-fence\t{state}\n"
        if rest == ["hooks", "list"]:
            return 0, "".join(f"pre_tool_call  {h}\n" for h in self.shell_hooks[profile])
        if rest == ["plugins", "enable", "kgme-fence"]:
            self.enabled[profile] = True
            return 0, "enabled kgme-fence\n"
        return 2, ""


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """A home whose hook is the legacy wrapper over an interpreter stub that exits 1."""
    home = tmp_path / "home"
    hooks = home / ".hermes/hooks"
    hooks.mkdir(parents=True)
    (home / ".hermes/profiles/kgme-conductor").mkdir(parents=True)
    stub = tmp_path / "py dir/python"
    stub.parent.mkdir()
    stub.write_text("#!/bin/sh\nexit 1\n")
    stub.chmod(0o755)
    hook = hooks / "kgme-fence"
    hook.write_text(LEGACY.format(py=shlex.quote(str(stub))))
    hook.chmod(0o755)
    paths = hooks / "kgme-fence.paths"
    paths.write_text(PATHS_TEXT)
    paths.chmod(0o600)
    (home / ".hermes/config.yaml").write_text("hooks: {}\n")
    return home


def stub_of(home: Path) -> str:
    return install.hook_python((home / install.HOOK_UNDER_HOME).read_text()) or ""


def plugin_dirs(home: Path) -> list[Path]:
    return [install.profile_home(home, p) / install.PLUGIN_UNDER_PROFILE
            for p in ("default", "kgme-conductor")]  # fmt: skip


def test_the_legacy_hook_is_not_current_and_the_new_one_is(home: Path) -> None:
    text = (home / install.HOOK_UNDER_HOME).read_text()
    assert not install.wrapper_current(text)
    assert install.wrapper_current(fence.wrapper(stub_of(home)))
    assert install.wrapper_current(fence.wrapper("/a path/with 'quotes'/python"))
    assert not install.wrapper_current(fence.wrapper("/x/python") + "\n")
    assert not install.wrapper_current("#!/bin/sh\nexit 0\n")


def test_the_whole_sequence(home: Path, capsys: pytest.CaptureFixture) -> None:
    hook = home / install.HOOK_UNDER_HOME
    paths = home / ".hermes/hooks/kgme-fence.paths"
    paths_before = (paths.read_bytes(), paths.stat().st_mode, paths.stat().st_ino)
    hermes = FakeHermes(hook)
    python = stub_of(home)

    # status fails on the fixture.
    assert install.run_status(home, hermes) != 0
    assert "upgrade-wrapper" in capsys.readouterr().out

    # install refuses, naming the upgrade, and copies nothing.
    assert install.run_install(home, hermes, None) != 0
    assert "uv run --frozen kgme fence upgrade-wrapper" in capsys.readouterr().err
    assert not any(d.exists() for d in plugin_dirs(home))
    assert not any(c[2:3] == ["plugins"] and "enable" in c for c in hermes.calls)

    # upgrade-wrapper keeps the interpreter and leaves the paths file alone.
    old_sha = hashlib.sha256(hook.read_bytes()).hexdigest()
    assert install.run_upgrade_wrapper(home) == 0
    printed = capsys.readouterr().out
    assert hook.read_text() == fence.wrapper(python)
    assert stub_of(home) == python
    assert hook.stat().st_mode & 0o777 == 0o755
    assert old_sha in printed and hashlib.sha256(hook.read_bytes()).hexdigest() in printed
    assert (paths.read_bytes(), paths.stat().st_mode, paths.stat().st_ino) == paths_before
    assert sorted(p.name for p in hook.parent.iterdir()) == ["kgme-fence", "kgme-fence.paths"]

    # The upgraded hook in plugin mode over an exit-1 interpreter is "fence unavailable".
    done = subprocess.run([str(hook), "--plugin"], input="{}", capture_output=True, text=True,
                          check=False)  # fmt: skip
    assert done.returncode == fence.FENCE_UNAVAILABLE == 3, done.stderr

    # Upgrading again is a no-op that exits 0.
    assert install.run_upgrade_wrapper(home) == 0
    assert "current" in capsys.readouterr().out

    # install then copies the plugin folder into each profile and enables it.
    assert install.run_install(home, hermes, None) == 0
    source = install.read_plugin_source()
    for folder in plugin_dirs(home):
        assert (folder / "__init__.py").read_bytes() == (source / "__init__.py").read_bytes()
        assert (folder / "plugin.yaml").read_bytes() == (source / "plugin.yaml").read_bytes()
        assert not (folder / "__pycache__").exists()
    assert hermes.enabled == {"default": True, "kgme-conductor": True}
    assert (paths.read_bytes(), paths.stat().st_mode, paths.stat().st_ino) == paths_before

    # status passes after the upgrade and the install.
    capsys.readouterr()
    assert install.run_status(home, hermes) == 0, capsys.readouterr().out


def test_install_one_profile(home: Path) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, hermes, "kgme-conductor") == 0
    default, conductor = plugin_dirs(home)
    assert conductor.is_dir() and not default.exists()
    assert hermes.enabled == {"default": False, "kgme-conductor": True}


def test_install_refuses_an_unknown_profile(home: Path) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, hermes, "../escape") != 0
    assert install.run_install(home, hermes, "nobody") != 0
    assert not any(d.exists() for d in plugin_dirs(home))


def test_status_fails_while_the_shell_hook_is_configured(
    home: Path, capsys: pytest.CaptureFixture
) -> None:
    hook = home / install.HOOK_UNDER_HOME
    hermes = FakeHermes(hook)
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, hermes, None) == 0
    hermes.shell_hooks["default"] = [str(hook)]
    capsys.readouterr()
    assert install.run_status(home, hermes) != 0
    out = capsys.readouterr().out
    assert "default" in out and "shell hook" in out
    hermes.shell_hooks["default"] = []
    assert install.run_status(home, hermes) == 0


def test_status_fails_while_the_plugin_is_not_enabled(
    home: Path, capsys: pytest.CaptureFixture
) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)
    assert install.run_upgrade_wrapper(home) == 0
    capsys.readouterr()
    assert install.run_status(home, hermes) != 0
    out = capsys.readouterr().out
    assert "is current" in out and "kgme-fence is not enabled" in out


def test_install_fails_when_enable_fails(home: Path) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)

    def refusing(argv: list[str]) -> tuple[int, str]:
        return (1, "") if argv[2:4] == ["plugins", "enable"] else hermes(argv)

    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, refusing, None) != 0


def test_install_again_leaves_no_stale_file(home: Path) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, hermes, None) == 0
    stale = plugin_dirs(home)[0] / "old_module.py"
    stale.write_text("x")
    assert install.run_install(home, hermes, None) == 0
    assert not stale.exists() and (plugin_dirs(home)[0] / "__init__.py").exists()
    siblings = [p.name for p in plugin_dirs(home)[0].parent.iterdir()]
    assert siblings == ["kgme-fence"]


@pytest.mark.parametrize("listing", [
    "◆ default\n  kgme-conductor\n",          # an unknown marker: a row it cannot read
    "default\nkgme-conductor\n3 profiles\n",   # a footer read as a name with no folder
    "default\n",                               # a profile folder hermes did not list
    "kgme-conductor\n",                        # default not listed
])  # fmt: skip
def test_the_profile_walk_fails_closed(home: Path, listing: str) -> None:
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)

    def listing_hermes(argv: list[str]) -> tuple[int, str]:
        return (0, listing) if argv == ["profile", "list"] else hermes(argv)

    assert install.run_upgrade_wrapper(home) == 0
    hermes.enabled = {"default": True, "kgme-conductor": True}
    assert install.run_status(home, listing_hermes) != 0
    assert install.run_install(home, listing_hermes, None) != 0
    assert not any(d.exists() for d in plugin_dirs(home))
    assert not (home / ".hermes/profiles/3").exists()


def test_profile_names_skips_headers_and_rules() -> None:
    table = "Profiles:\n NAME   MODEL\n ────── ─────\n * default  x\n   kgme-conductor  y\n\n"
    assert install.profile_names(table) == ["default", "kgme-conductor"]
    assert isinstance(install.profile_names("✓ default\n"), str)


def test_status_fails_closed_on_a_failing_hermes(home: Path) -> None:
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_status(home, lambda argv: (1, "")) != 0
    assert install.run_status(home, lambda argv: (0, "")) != 0  # no profiles is not a pass


def test_status_never_opens_config_yaml(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real_open = builtins.open

    def guarded(file, *a, **k):
        assert "config.yaml" not in str(file), "status opened config.yaml"
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", guarded)
    monkeypatch.setattr(io, "open", guarded)
    hermes = FakeHermes(home / install.HOOK_UNDER_HOME)
    assert install.run_status(home, hermes) != 0
    assert install.run_upgrade_wrapper(home) == 0
    assert install.run_install(home, hermes, None) == 0
    assert install.run_status(home, hermes) == 0


def test_upgrade_stops_when_the_py_line_is_missing(home: Path) -> None:
    hook = home / install.HOOK_UNDER_HOME
    hook.write_text("#!/bin/sh\nexit 2\n")
    assert install.run_upgrade_wrapper(home) != 0
    assert hook.read_text() == "#!/bin/sh\nexit 2\n"
    assert install.hook_python("py='a' 'b'\n") is None
    assert install.hook_python("py='/x y/python'\n") == "/x y/python"


def test_the_cli_dispatches_fence(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []

    def fake(action: str, profile: str | None) -> int:
        seen.append((action, profile))
        return 0

    monkeypatch.setattr(install, "run_fence", fake)
    assert cli.main(["fence", "status"]) == 0
    assert cli.main(["fence", "install", "--profile", "default"]) == 0
    assert cli.main(["fence", "upgrade-wrapper"]) == 0
    assert seen == [("status", None), ("install", "default"), ("upgrade-wrapper", None)]
    with pytest.raises(SystemExit):
        cli.main(["fence", "uninstall"])


@pytest.mark.parametrize("command", ["kgme fence install", "kgme fence install --profile x",
                                     "kgme fence upgrade-wrapper"])  # fmt: skip
def test_the_fence_refuses_michous_fence_commands(tmp_path: Path, command: str) -> None:
    fenced = make_home(tmp_path)
    assert not run(fenced, command).allow


def test_the_fence_lets_the_conductor_run_status(tmp_path: Path) -> None:
    fenced = make_home(tmp_path)
    assert run(fenced, "kgme fence status").allow
    assert not run(fenced, "kgme skills install").allow
    assert run(fenced, "kgme skills").allow
