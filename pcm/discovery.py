"""Git repository discovery."""

from pathlib import Path


def find_git_repos(root: Path | str, *, existing_only: bool = False) -> list[Path]:
    """
    Find all git repositories under root (including root itself).

    If existing_only=True, only return repos that have a .pre-commit-config.d/ directory.
    """
    root = Path(root)
    repos: list[Path] = []

    for git_dir in root.rglob(".git"):
        if git_dir.is_dir():
            repo = git_dir.parent
            if existing_only and not (repo / ".pre-commit-config.d").is_dir():
                continue
            repos.append(repo)

    repos.sort()
    return repos
