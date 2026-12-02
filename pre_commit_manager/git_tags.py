"""Resolve stable release tags through the Git protocol."""

from git.cmd import Git
from git.exc import GitCommandError
from loguru import logger

from pre_commit_manager.release_versions import parse_release_version


def _tag_names(output: str) -> list[str]:
    """Extract tag names from git ls-remote output."""
    tags: list[str] = []
    for line in output.splitlines():
        _, separator, ref = line.partition("\t")
        if not separator or not ref.startswith("refs/tags/"):
            continue
        tag = ref.removeprefix("refs/tags/").removesuffix("^{}")
        tags.append(tag)
    return tags


def _latest_stable_tag(tags: list[str]) -> str | None:
    """Select the highest stable version while preserving its original tag."""
    candidates = [
        (version, tag)
        for tag in set(tags)
        if (version := parse_release_version(tag, stable_only=True)) is not None
    ]
    if not candidates:
        return None
    _, tag = max(candidates)
    return tag


def fetch_latest_git_tag(repo_url: str) -> str | None:
    """Fetch and select the latest stable version tag via Git."""
    git = Git()
    try:
        output = str(git.ls_remote("--tags", repo_url))
    except GitCommandError as error:
        logger.warning(f"Failed to fetch tags for {repo_url}: {error}")
        return None
    return _latest_stable_tag(_tag_names(output))
