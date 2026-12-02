"""Git repository discovery."""

from pathlib import Path


def find_git_repos(
    root: Path | str,
    *,
    existing_only: bool = False,
    recursive: bool = False,
) -> list[Path]:
    """Find git repositories under root (including root itself).

    By default, skips repos nested inside other repos (submodules / subdirs).
    With recursive=True, finds all repos including nested ones.
    With existing_only=True, only returns repos that have a .pre-commit-config.d/.
    """
    root = Path(root)
    repos: list[Path] = []
    found_repo_paths: set[Path] = set()

    for git_dir in root.rglob(".git"):
        if not git_dir.is_dir():
            continue
        repo = git_dir.parent

        # Skip repos nested inside already-found repos (unless recursive)
        if not recursive and any(
            repo.is_relative_to(found) and repo != found for found in found_repo_paths
        ):
            continue

        if existing_only and not (repo / ".pre-commit-config.d").is_dir():
            continue

        repos.append(repo)
        found_repo_paths.add(repo)

    repos.sort()
    return repos
