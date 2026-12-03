import pytest

from kgme import loop_outputs, workspace
from kgme.crew import Task


@pytest.mark.blocking
def test_outputs_keep_the_makefile_and_drop_other_bare_top_level_names():
    text = "## Outputs\n- `Makefile`\n- `LICENSE`\n"
    assert loop_outputs.parse_outputs(text) == ["Makefile"]


@pytest.mark.blocking
def test_workspace_create_takes_the_makefile_among_a_tasks_outputs(tmp_path):
    settings = {"crew": {"root": str(tmp_path / "work")}}
    (tmp_path / "work" / "handoff-0999-t").mkdir(parents=True)
    makefile = Task("HANDOFF-0999", "t", ("Makefile", "kgme/x.py"), "true", harness="claude")
    with pytest.raises(ValueError, match="exists"):
        workspace.run_create(settings, tmp_path, makefile)
    license_ = Task("HANDOFF-0999", "t", ("LICENSE",), "true", harness="claude")
    with pytest.raises(ValueError, match="Outputs must be relative paths"):
        workspace.run_create(settings, tmp_path, license_)
