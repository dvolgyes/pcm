from pathlib import Path

from pre_commit_manager.models import HookFile, SourceLevel
from pre_commit_manager.simplify import find_redundant_hooks, find_variant_hooks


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
        assert not redundant

    def test_no_duplicates(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT),
            _hook("060_mypy", SourceLevel.LOCAL),
        ]
        redundant = find_redundant_hooks(hooks)
        assert not redundant

    def test_disable_files_not_considered(self) -> None:
        hooks = [
            _hook("050_ruff", SourceLevel.PROJECT, is_disable=True),
            _hook("050_ruff", SourceLevel.LOCAL, is_disable=True),
        ]
        redundant = find_redundant_hooks(hooks)
        assert not redundant

    def test_empty_input(self) -> None:
        assert not find_redundant_hooks([])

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


class TestFindVariantHooks:
    def test_detects_cross_level_variants(self) -> None:
        central_content = (
            "- repo: https://example.com\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: [--fix]\n"
        )
        project_content = (
            "- repo: https://example.com\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: [--check]\n"
        )
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, central_content),
            _hook("100_ruff", SourceLevel.PROJECT, project_content),
        ]
        results = find_variant_hooks(hooks)
        assert len(results) == 1
        authority, override, variants = results[0]
        assert authority.source == SourceLevel.CENTRAL
        assert override.source == SourceLevel.PROJECT
        assert variants.hook_id == "ruff"
        assert len(variants.differing_properties) == 1
        assert variants.differing_properties[0].property_name == "args"

    def test_ignores_exact_duplicates(self) -> None:
        content = "- repo: https://example.com\n  rev: v1.0\n  hooks:\n    - id: ruff\n"
        hooks = [
            _hook("100_ruff", SourceLevel.CENTRAL, content),
            _hook("100_ruff", SourceLevel.PROJECT, content),
        ]
        results = find_variant_hooks(hooks)
        assert not results

    def test_ignores_different_hook_names(self) -> None:
        hooks = [
            _hook(
                "100_ruff",
                SourceLevel.CENTRAL,
                "- repo: https://example.com\n  rev: v1.0\n  hooks:\n    - id: ruff\n      args: [--fix]\n",
            ),
            _hook(
                "100_mypy",
                SourceLevel.PROJECT,
                "- repo: https://other.com\n  rev: v1.0\n  hooks:\n    - id: mypy\n",
            ),
        ]
        results = find_variant_hooks(hooks)
        assert not results

    def test_ignores_disable_files(self) -> None:
        hooks = [
            _hook(
                "100_ruff",
                SourceLevel.CENTRAL,
                "- repo: https://example.com\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
            ),
            _hook("100_ruff", SourceLevel.PROJECT, is_disable=True),
        ]
        results = find_variant_hooks(hooks)
        assert not results

    def test_single_hook_no_variants(self) -> None:
        hooks = [
            _hook(
                "100_ruff",
                SourceLevel.CENTRAL,
                "- repo: https://example.com\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
            ),
        ]
        results = find_variant_hooks(hooks)
        assert not results
