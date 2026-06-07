from pathlib import Path

from pcm.hooks import collect_hooks, validate_hooks
from pcm.models import SourceLevel
from pcm.renderer import render_hooks
from pcm.resolver import resolve_hooks


def test_default_configs_include_refurb_hook() -> None:
    root = Path(__file__).parents[1]
    hooks = collect_hooks(root / "default-configs", SourceLevel.CENTRAL)

    validate_hooks(hooks)
    output = render_hooks(resolve_hooks(hooks))

    assert "# Source: 202_refurb.yaml [central]" in output
    assert "skip: [deptry, refurb]" in output
    assert "id: refurb" in output
    assert "entry: uvx refurb . --ignore FURB184,FURB118,FURB113" in output
    assert "pass_filenames: false" in output
