"""Resolve stable release tags from GitHub metadata."""

from typing import cast

import httpx2
from loguru import logger

from pre_commit_manager.yamlio.is_map import is_map


def _release_tag_from_response(
    response: httpx2.Response, owner: str, repo: str
) -> str | None:
    """Extract a release tag from a GitHub API response."""
    if response.status_code == 404:
        logger.debug(f"No GitHub release found for {owner}/{repo}; trying Git tags")
        return None
    if response.status_code != 200:
        logger.warning(
            f"GitHub release lookup failed for {owner}/{repo}: HTTP "
            + f"{response.status_code}; trying Git tags"
        )
        return None

    try:
        payload = cast("object", response.json())
    except ValueError as error:
        logger.warning(
            f"Invalid GitHub release response for {owner}/{repo}: {error}; "
            + "trying Git tags"
        )
        return None
    if not is_map(payload):
        logger.warning(
            f"Invalid GitHub release payload for {owner}/{repo}; trying Git tags"
        )
        return None
    tag = payload.get("tag_name")
    if not isinstance(tag, str) or not tag:
        logger.warning(
            f"GitHub release payload has no tag for {owner}/{repo}; trying Git tags"
        )
        return None
    return tag


def fetch_latest_github_release(owner: str, repo: str) -> str | None:
    """Fetch GitHub's latest stable published release tag."""
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    try:
        response = httpx2.get(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2026-03-10",
            },
            timeout=10,
            follow_redirects=True,
        )
    except httpx2.HTTPError as error:
        logger.warning(
            f"Failed to fetch latest GitHub release for {owner}/{repo}: {error}"
        )
        return None
    return _release_tag_from_response(response, owner, repo)
