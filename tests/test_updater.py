from pathlib import Path
from unittest.mock import patch

import pytest

from pcm.updater import fetch_latest_tag, update_rev_in_file


class TestFetchLatestTag:
    def test_github_api(self) -> None:
        with patch("pcm.updater._fetch_github_latest_tag", return_value="v2.0.0"):
            result = fetch_latest_tag("https://github.com/astral-sh/ruff-pre-commit")
            assert result == "v2.0.0"

    def test_non_github_returns_none(self) -> None:
        result = fetch_latest_tag("https://gitlab.com/some/repo")
        assert result is None

    def test_local_repo_returns_none(self) -> None:
        result = fetch_latest_tag("local")
        assert result is None


class TestUpdateRevInFile:
    def test_updates_rev(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        hook_file.write_text(
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "  rev: v1.0.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        content = hook_file.read_text()
        assert "v2.0.0" in content
        assert "v1.0.0" not in content

    def test_no_change_when_same(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        hook_file.write_text(
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "  rev: v1.0.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
        )
        updated = update_rev_in_file(hook_file, "v1.0.0")
        assert not updated

    def test_preserves_yaml_structure(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        original = (
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "  rev: v1.0.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: ['--fix']\n"
        )
        hook_file.write_text(original)
        update_rev_in_file(hook_file, "v2.0.0")
        content = hook_file.read_text()
        assert "args: ['--fix']" in content

    def test_skip_disable_file(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.DISABLE"
        hook_file.write_text("")
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert not updated
