"""Read hook ids from a proposal file."""

from pathlib import Path

from pre_commit_manager.yamlio.ids import hook_ids
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def load_existing_hook_ids(target_path: Path) -> set[str]:
    """Read an existing proposal file and return set of hook_ids already present."""
    if not target_path.is_file():
        return set()
    return hook_ids(repo_entries(load_text(target_path.read_text(encoding="utf-8"))))
