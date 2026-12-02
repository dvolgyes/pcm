"""Resolve latest stable releases for repository URLs."""

import re

from pre_commit_manager.git_tags import fetch_latest_git_tag
from pre_commit_manager.github_releases import fetch_latest_github_release


_GITHUB_RE = re.compile(
    r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?"
)


def _github_repository(repo_url: str) -> tuple[str, str] | None:
    """Extract a GitHub owner and repository from a supported URL."""
    match = _GITHUB_RE.fullmatch(repo_url)
    if match is None:
        return None
    return match.group(1), match.group(2)


def fetch_latest_tag(repo_url: str) -> str | None:
    """Resolve the latest stable release tag for a repository URL."""
    if repo_url == "local":
        return None
    github_repository = _github_repository(repo_url)
    if github_repository is not None:
        owner, repo = github_repository
        release = fetch_latest_github_release(owner, repo)
        if release is not None:
            return release
    return fetch_latest_git_tag(repo_url)
