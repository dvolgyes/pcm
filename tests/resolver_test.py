from pathlib import Path

from pre_commit_manager.models import HookFile, SourceLevel
from pre_commit_manager.resolver import resolve_hooks


def _hook(
    name: str,
    source: SourceLevel,
    *,
    is_disable: bool = False,
    content: str = "repos:\n- repo: x\n",
) -> HookFile:
    priority = int(name[:3])
    ext = "DISABLE" if is_disable else "yaml"
    return HookFile(
        path=Path(f"/fake/{name}.{ext}"),
        source=source,
        priority=priority,
        name=name,
        is_disable=is_disable,
        content="" if is_disable else content,
    )


class TestResolveHooks:
    def test_single_hook(self) -> None:
        hooks = [_hook("050_ruff", SourceLevel.PROJECT)]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert resolved[0].name == "050_ruff"
        assert not resolved[0].disabled

    def test_sorted_by_priority(self) -> None:
        hooks = [
            _hook("200_mypy", SourceLevel.PROJECT),
            _hook("050_ruff", SourceLevel.PROJECT),
            _hook("100_black", SourceLevel.PROJECT),
        ]
        resolved = resolve_hooks(hooks)
        assert [r.priority for r in resolved] == [50, 100, 200]

    def test_local_overrides_project(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, content="project content"),
            _hook("050_ruff", SourceLevel.LOCAL, content="local content"),
        ]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert resolved[0].source == SourceLevel.LOCAL
        assert resolved[0].yaml_content == "local content"

    def test_project_overrides_central(self) -> None:
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content="central"),
            _hook("100_ruff", SourceLevel.PROJECT, content="project"),
        ]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert resolved[0].source == SourceLevel.PROJECT

    def test_disable_at_higher_level(self) -> None:
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content="central"),
            _hook("100_ruff", SourceLevel.PROJECT, is_disable=True),
        ]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert resolved[0].disabled

    def test_reenable_at_higher_level(self) -> None:
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content="central"),
            _hook("100_ruff", SourceLevel.PROJECT, is_disable=True),
            _hook("100_ruff", SourceLevel.LOCAL, content="local override"),
        ]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert not resolved[0].disabled
        assert resolved[0].yaml_content == "local override"

    def test_also_in_tracks_other_sources(self) -> None:
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content="central"),
            _hook("100_ruff", SourceLevel.PROJECT, content="project"),
        ]
        resolved = resolve_hooks(hooks)
        assert "central" in resolved[0].also_in

    def test_empty_input(self) -> None:
        assert not resolve_hooks([])

    def test_multiple_independent_hooks(self) -> None:
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL),
            _hook("200_mypy", SourceLevel.PROJECT),
        ]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 2
        assert resolved[0].name == "100_ruff"
        assert resolved[1].name == "200_mypy"

    def test_disable_only_no_prior_yaml(self) -> None:
        hooks = [_hook("050_ruff", SourceLevel.LOCAL, is_disable=True)]
        resolved = resolve_hooks(hooks)
        assert len(resolved) == 1
        assert resolved[0].disabled
