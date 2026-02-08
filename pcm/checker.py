"""Pre-commit install detection."""

from pathlib import Path


def check_pre_commit_installed(repo: Path | str) -> bool:
    """Check if a pre-commit hook is installed in a git repo."""
    repo = Path(repo)
    hook_path = repo / ".git" / "hooks" / "pre-commit"
    return hook_path.is_file()
