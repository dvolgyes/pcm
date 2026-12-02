from pathlib import Path

from pre_commit_manager.hooks import collect_hooks, validate_hooks
from pre_commit_manager.models import SourceLevel
from pre_commit_manager.renderer import render_hooks
from pre_commit_manager.resolver import resolve_hooks
from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq
from pre_commit_manager.yamlio.load import load_text


def test_default_configs_include_refurb() -> None:
    root = Path(__file__).parents[1]
    hooks = collect_hooks(root / "default-configs", SourceLevel.CENTRAL)

    validate_hooks(hooks)
    output = render_hooks(resolve_hooks(hooks))

    assert "# Source: 202_refurb.yaml [central]" in output
    loaded = load_text(output)
    ci = loaded.get("ci") if is_map(loaded) else None
    skip = ci.get("skip") if is_map(ci) else None
    assert is_seq(skip)
    assert {"deptry", "refurb"} <= {str(item) for item in skip}
    assert "id: refurb" in output
    assert "entry: uvx refurb . --ignore FURB184,FURB118,FURB113" in output
    assert "pass_filenames: false" in output
