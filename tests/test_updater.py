from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pcm.updater import _fetch_github_latest_tag, fetch_latest_tag, update_rev_in_file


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

    def test_falls_back_to_tags_api(self) -> None:
        """When /releases/latest returns 404, fall back to /tags endpoint."""
        release_resp = MagicMock()
        release_resp.status_code = 404

        tags_resp = MagicMock()
        tags_resp.status_code = 200
        tags_resp.json.return_value = [{"name": "v1.2.3"}]

        with patch("pcm.updater.httpx.get") as mock_get:
            mock_get.side_effect = [release_resp, tags_resp]
            result = _fetch_github_latest_tag("pre-commit", "mirrors-mypy")

        assert result == "v1.2.3"
        assert mock_get.call_count == 2

    def test_releases_api_succeeds_no_fallback(self) -> None:
        """When /releases/latest succeeds, don't call /tags."""
        release_resp = MagicMock()
        release_resp.status_code = 200
        release_resp.json.return_value = {"tag_name": "v2.0.0"}

        with patch("pcm.updater.httpx.get", return_value=release_resp) as mock_get:
            result = _fetch_github_latest_tag("astral-sh", "ruff-pre-commit")

        assert result == "v2.0.0"
        assert mock_get.call_count == 1

    def test_both_apis_fail_returns_none(self) -> None:
        """When both /releases/latest and /tags fail, return None."""
        release_resp = MagicMock()
        release_resp.status_code = 404

        tags_resp = MagicMock()
        tags_resp.status_code = 403

        with patch("pcm.updater.httpx.get") as mock_get:
            mock_get.side_effect = [release_resp, tags_resp]
            result = _fetch_github_latest_tag("some", "repo")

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
