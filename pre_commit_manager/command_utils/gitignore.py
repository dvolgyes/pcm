"""Keep local hook directories out of version control."""

from pathlib import Path

from loguru import logger

_ENTRY = ".pre-commit-local-config.d/"


def ensure_local_in_gitignore(repo: Path) -> None:
    """Auto-add .pre-commit-local-config.d/ to .gitignore if missing."""
    gitignore = repo / ".gitignore"
    content = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    if _ENTRY in content:
        return
    if content and not content.endswith("\n"):
        content += "\n"
    _ = gitignore.write_text(f"{content}{_ENTRY}\n", encoding="utf-8")
    logger.info(f"Added {_ENTRY} to {gitignore}")
