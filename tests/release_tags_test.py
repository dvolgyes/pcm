"""Verify stable release tag resolution."""

from dataclasses import dataclass, field
from unittest.mock import patch

import httpx2
import pytest
from git.exc import GitCommandError

from pre_commit_manager.git_tags import fetch_latest_git_tag
from pre_commit_manager.release_tags import fetch_latest_tag

_GET = "pre_commit_manager.github_releases.httpx2.get"
_GIT = "pre_commit_manager.git_tags.Git"


@dataclass
class _FakeGit:
    """Git client stand-in that answers ``ls-remote`` with a fixed result.

    Attributes:
        output: The ``ls-remote`` output, or the error to raise.
        calls: Arguments of every ``ls-remote`` call.
    """

    output: str | Exception
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def ls_remote(self, *args: str) -> str:
        """Record the call and return or raise the stored result."""
        self.calls.append(args)
        if isinstance(self.output, Exception):
            raise self.output
        return self.output


def _git_with_release_tag() -> _FakeGit:
    """Build a Git client exposing one stable release tag."""
    return _FakeGit("abc123\trefs/tags/v2.0.0")


class TestFetchLatestTag:
    """Verify forge metadata and generic Git fallback behavior."""

    def test_github_release_is_preferred_over_git_tags(self) -> None:
        """Prefer a published GitHub release over raw repository tags."""
        response = httpx2.Response(200, json={"tag_name": "4.2.2"})

        with (
            patch(_GET, return_value=response),
            patch(_GIT) as mock_git,
        ):
            result = fetch_latest_tag("https://github.com/sqlfluff/sqlfluff")

        assert result == "4.2.2"
        mock_git.assert_not_called()

    def test_github_api_failure_falls_back_to_stable_git_tag(self) -> None:
        """Fall back to the highest stable tag when GitHub is unavailable."""
        git = _FakeGit(
            "aaa\trefs/tags/untagged-eb9d263623ead02fd9ca\n"
            + "bbb\trefs/tags/4.3.0rc1\n"
            + "ccc\trefs/tags/4.2.2\n"
            + "ddd\trefs/tags/4.1.0"
        )

        with (
            patch(_GET, return_value=httpx2.Response(403)),
            patch(_GIT, return_value=git),
        ):
            result = fetch_latest_tag("https://github.com/sqlfluff/sqlfluff")

        assert result == "4.2.2"

    def test_github_network_error_falls_back_to_git(self) -> None:
        """Fall back to Git when the GitHub request cannot complete."""
        with (
            patch(_GET, side_effect=httpx2.HTTPError("network failure")),
            patch(_GIT, return_value=_git_with_release_tag()),
        ):
            result = fetch_latest_tag("https://github.com/some/repo")

        assert result == "v2.0.0"

    def test_github_repository_without_releases_falls_back_to_git(self) -> None:
        """Fall back to Git when GitHub reports no published release."""
        with (
            patch(_GET, return_value=httpx2.Response(404)),
            patch(_GIT, return_value=_git_with_release_tag()),
        ):
            result = fetch_latest_tag("https://github.com/some/repo")

        assert result == "v2.0.0"

    @pytest.mark.parametrize("payload", [[], {}, {"tag_name": ""}])
    def test_github_invalid_payload_falls_back_to_git(self, payload: object) -> None:
        """Fall back to Git when release metadata has no usable tag."""
        with (
            patch(_GET, return_value=httpx2.Response(200, json=payload)),
            patch(_GIT, return_value=_git_with_release_tag()),
        ):
            result = fetch_latest_tag("https://github.com/some/repo")

        assert result == "v2.0.0"

    def test_github_invalid_json_falls_back_to_git(self) -> None:
        """Fall back to Git when GitHub returns malformed JSON."""
        with (
            patch(_GET, return_value=httpx2.Response(200, content=b"not json")),
            patch(_GIT, return_value=_git_with_release_tag()),
        ):
            result = fetch_latest_tag("https://github.com/some/repo")

        assert result == "v2.0.0"

    def test_git_fallback_selects_latest_stable_version(self) -> None:
        """Ignore prerelease and untagged refs during Git fallback."""
        git = _FakeGit(
            "aaa\trefs/tags/untagged-eb9d263623ead02fd9ca\n"
            + "bbb\trefs/tags/v2.1.0rc1\n"
            + "ccc\trefs/tags/v2.0.0\n"
            + "ddd\trefs/tags/v1.9.0"
        )

        with patch(_GIT, return_value=git):
            result = fetch_latest_git_tag("https://gitlab.com/some/repo")

        assert result == "v2.0.0"
        assert git.calls == [("--tags", "https://gitlab.com/some/repo")]

    def test_handles_annotated_tag_dereference(self) -> None:
        """Collapse an annotated tag and its dereferenced companion."""
        git = _FakeGit(
            "aaa\trefs/tags/v2.0.0\nbbb\trefs/tags/v2.0.0^{}\nccc\trefs/tags/v1.0.0"
        )

        with patch(_GIT, return_value=git):
            result = fetch_latest_git_tag("https://gitlab.com/some/repo")

        assert result == "v2.0.0"

    def test_rejects_non_release_and_prerelease_tags(self) -> None:
        """Return absence when no stable version tag exists."""
        git = _FakeGit(
            "aaa\trefs/tags/untagged-deadbeef\n"
            + "bbb\trefs/tags/latest\n"
            + "ccc\trefs/tags/v3.0.0b1"
        )

        with patch(_GIT, return_value=git):
            result = fetch_latest_git_tag("https://gitlab.com/some/repo")

        assert result is None

    def test_git_ls_remote_error_returns_none(self) -> None:
        """Return absence when Git cannot read remote tags."""
        git = _FakeGit(GitCommandError("ls-remote", 128))

        with patch(_GIT, return_value=git):
            result = fetch_latest_git_tag("https://gitlab.com/bad/repo")

        assert result is None

    def test_empty_git_output_returns_none(self) -> None:
        """Return absence when a repository exposes no tags."""
        with patch(_GIT, return_value=_FakeGit("")):
            result = fetch_latest_git_tag("https://gitlab.com/no-tags/repo")

        assert result is None

    def test_non_github_url_uses_git_without_http(self) -> None:
        """Use generic Git resolution directly for non-GitHub URLs."""
        with (
            patch(_GET) as mock_get,
            patch(_GIT, return_value=_FakeGit("abc123\trefs/tags/v3.0.0")),
        ):
            result = fetch_latest_tag("https://gitlab.com/some/repo")

        assert result == "v3.0.0"
        mock_get.assert_not_called()

    def test_local_repo_returns_none_without_io(self) -> None:
        """Skip local repositories without performing network I/O."""
        with (
            patch(_GET) as mock_get,
            patch(_GIT) as mock_git,
        ):
            result = fetch_latest_tag("local")

        assert result is None
        mock_get.assert_not_called()
        mock_git.assert_not_called()
