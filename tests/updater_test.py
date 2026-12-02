from pathlib import Path

from pre_commit_manager.updater import update_rev_in_file
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


class TestUpdateRevInFile:
    def test_updates_rev(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        _ = hook_file.write_text(
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            + "  rev: v1.0.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        content = hook_file.read_text()
        assert content.startswith("---\n- repo:")
        assert "v2.0.0" in content
        assert "v1.0.0" not in content

    def test_keeps_single_document_delimiter(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        _ = hook_file.write_text(
            "---\n"
            + "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            + "  rev: v1.0.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        assert hook_file.read_text().startswith("---\n- repo:")

    def test_updates_rev_in_repos_mapping(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        _ = hook_file.write_text(
            "repos:\n"
            + "  - repo: https://github.com/astral-sh/ruff-pre-commit\n"
            + "    rev: v1.0.0\n"
            + "    hooks:\n"
            + "      - id: ruff\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        content = hook_file.read_text()
        assert "v2.0.0" in content
        assert "v1.0.0" not in content

    def test_no_change_when_same(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        original = (
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "  rev: v1.0.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
        )
        _ = hook_file.write_text(original)
        updated = update_rev_in_file(hook_file, "v1.0.0")
        assert not updated
        assert hook_file.read_text() == original

    def test_preserves_yaml_structure(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        original = (
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "  rev: v1.0.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: ['--fix']\n"
        )
        _ = hook_file.write_text(original)
        _ = update_rev_in_file(hook_file, "v2.0.0")
        content = hook_file.read_text()
        assert "args: ['--fix']" in content

    def test_skip_disable_file(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.DISABLE"
        _ = hook_file.write_text("")
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert not updated

    def test_strips_rev_from_local_repo(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "999_local.yaml"
        _ = hook_file.write_text(
            "- repo: local\n  rev: ''\n  hooks:\n    - id: my-hook\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        data = repo_entries(load_text(hook_file.read_text()))
        assert "rev" not in data[0]

    def test_strips_rev_from_meta_repo(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "999_meta.yaml"
        _ = hook_file.write_text(
            "- repo: meta\n  rev: ''\n  hooks:\n    - id: check-hooks-apply\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        data = repo_entries(load_text(hook_file.read_text()))
        assert "rev" not in data[0]

    def test_malformed_yaml_returns_false(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_bad.yaml"
        _ = hook_file.write_text(": invalid: yaml: [\n")
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert not updated
