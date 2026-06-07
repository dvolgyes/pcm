from pathlib import Path
from unittest.mock import MagicMock, patch

import git as gitpython

from pcm.updater import _fetch_latest_tag_git, fetch_latest_tag, update_rev_in_file


class TestFetchLatestTag:
    def test_fetches_tag_via_git_ls_remote(self) -> None:
        mock_git = MagicMock()
        mock_git.ls_remote.return_value = (
            "abc123\trefs/tags/v2.0.0\ndef456\trefs/tags/v1.0.0"
        )
        with patch("pcm.updater.gitpython.cmd.Git", return_value=mock_git):
            result = _fetch_latest_tag_git(
                "https://github.com/astral-sh/ruff-pre-commit"
            )
        assert result == "v2.0.0"
        mock_git.ls_remote.assert_called_once_with(
            "--tags",
            "--sort=-v:refname",
            "https://github.com/astral-sh/ruff-pre-commit",
        )

    def test_handles_annotated_tag_deref(self) -> None:
        mock_git = MagicMock()
        mock_git.ls_remote.return_value = "abc123\trefs/tags/v2.0.0^{}"
        with patch("pcm.updater.gitpython.cmd.Git", return_value=mock_git):
            result = _fetch_latest_tag_git("https://github.com/some/repo")
        assert result == "v2.0.0"

    def test_git_ls_remote_error_returns_none(self) -> None:
        mock_git = MagicMock()
        mock_git.ls_remote.side_effect = gitpython.GitCommandError("ls-remote", 128)
        with patch("pcm.updater.gitpython.cmd.Git", return_value=mock_git):
            result = _fetch_latest_tag_git("https://github.com/bad/repo")
        assert result is None

    def test_empty_output_returns_none(self) -> None:
        mock_git = MagicMock()
        mock_git.ls_remote.return_value = ""
        with patch("pcm.updater.gitpython.cmd.Git", return_value=mock_git):
            result = _fetch_latest_tag_git("https://github.com/no-tags/repo")
        assert result is None

    def test_non_github_urls_are_supported(self) -> None:
        mock_git = MagicMock()
        mock_git.ls_remote.return_value = "abc123\trefs/tags/v3.0.0"
        with patch("pcm.updater.gitpython.cmd.Git", return_value=mock_git):
            result = fetch_latest_tag("https://gitlab.com/some/repo")
        assert result == "v3.0.0"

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

    def test_updates_rev_in_repos_mapping(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_ruff.yaml"
        hook_file.write_text(
            "repos:\n"
            "  - repo: https://github.com/astral-sh/ruff-pre-commit\n"
            "    rev: v1.0.0\n"
            "    hooks:\n"
            "      - id: ruff\n"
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

    def test_strips_rev_from_local_repo(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "999_local.yaml"
        hook_file.write_text("- repo: local\n  rev: ''\n  hooks:\n    - id: my-hook\n")
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        from ruamel.yaml import YAML

        yaml = YAML()
        data = yaml.load(hook_file.read_text())
        assert "rev" not in data[0]

    def test_strips_rev_from_meta_repo(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "999_meta.yaml"
        hook_file.write_text(
            "- repo: meta\n  rev: ''\n  hooks:\n    - id: check-hooks-apply\n"
        )
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert updated
        from ruamel.yaml import YAML

        yaml = YAML()
        data = yaml.load(hook_file.read_text())
        assert "rev" not in data[0]

    def test_malformed_yaml_returns_false(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "100_bad.yaml"
        hook_file.write_text(": invalid: yaml: [\n")
        updated = update_rev_in_file(hook_file, "v2.0.0")
        assert not updated
