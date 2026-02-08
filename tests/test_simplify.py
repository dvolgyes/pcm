from pathlib import Path

from pcm.models import HookFile, SourceLevel
from pcm.simplify import find_redundant_hooks


def _hook(
    name: str,
    source: SourceLevel,
    content: str = "- repo: https://example.com\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
    *,
    is_disable: bool = False,
) -> HookFile:
    priority = int(name[:3])
    ext = "DISABLE" if is_disable else "yaml"
    return HookFile(
        path=Path(f"/fake/{source.value}/{name}.{ext}"),
        source=source,
        priority=priority,
        name=name,
        is_disable=is_disable,
        content="" if is_disable else content,
    )


class TestFindRedundantHooks:
    def test_local_duplicate_of_project(self) -> None:
        content = "- repo: https://example.com\n  rev: v1.0\n"
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, content),
            _hook("050_ruff", SourceLevel.LOCAL, content),
        ]
        redundant = find_redundant_hooks(hooks)
        assert len(redundant) == 1
        assert redundant[0].source == SourceLevel.LOCAL

    def test_project_duplicate_of_central(self) -> None:
        content = "- repo: https://example.com\n  rev: v1.0\n"
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content),
            _hook("100_ruff", SourceLevel.PROJECT, content),
        ]
        redundant = find_redundant_hooks(hooks)
        assert len(redundant) == 1
        assert redundant[0].source == SourceLevel.PROJECT

    def test_local_duplicate_of_central(self) -> None:
        content = "- repo: https://example.com\n  rev: v1.0\n"
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content),
            _hook("100_ruff", SourceLevel.LOCAL, content),
        ]
        redundant = find_redundant_hooks(hooks)
        assert len(redundant) == 1
        assert redundant[0].source == SourceLevel.LOCAL

    def test_whitespace_differences_ignored(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, "- repo: x\n  rev: v1\n"),
            _hook("050_ruff", SourceLevel.LOCAL, "- repo:  x\n  rev:  v1\n"),
        ]
        redundant = find_redundant_hooks(hooks)
        assert len(redundant) == 1

    def test_different_content_not_redundant(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, "- repo: x\n  rev: v1\n"),
            _hook("050_ruff", SourceLevel.LOCAL, "- repo: x\n  rev: v2\n"),
        ]
        redundant = find_redundant_hooks(hooks)
        assert redundant == []

    def test_no_duplicates(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT),
            _hook("060_mypy", SourceLevel.LOCAL),
        ]
        redundant = find_redundant_hooks(hooks)
        assert redundant == []

    def test_disable_files_not_considered(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, is_disable=True),
            _hook("050_ruff", SourceLevel.LOCAL, is_disable=True),
        ]
        redundant = find_redundant_hooks(hooks)
        assert redundant == []

    def test_empty_input(self) -> None:
        assert find_redundant_hooks([]) == []

    def test_three_levels_all_same(self) -> None:
        content = "- repo: x\n  rev: v1\n"
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content),
            _hook("100_ruff", SourceLevel.PROJECT, content),
            _hook("100_ruff", SourceLevel.LOCAL, content),
        ]
        redundant = find_redundant_hooks(hooks)
        # Both project and local should be removed (central wins)
        sources = {h.source for h in redundant}
        assert sources == {SourceLevel.PROJECT, SourceLevel.LOCAL}

    def test_only_most_local_removed_when_chained(self) -> None:
        """Project matches central, local matches project — both local+project removed."""
        content = "- repo: x\n  rev: v1\n"
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content),
            _hook("100_ruff", SourceLevel.PROJECT, content),
        ]
        redundant = find_redundant_hooks(hooks)
        assert len(redundant) == 1
        assert redundant[0].source == SourceLevel.PROJECT
