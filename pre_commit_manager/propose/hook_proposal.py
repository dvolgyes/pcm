"""Hooks proposed for promotion."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class HookProposal:
    """A single hook proposed for promotion to central config.

    :ivar repo_url: Repository URL of the hook.
    :ivar hook_id: Hook id.
    :ivar hook_entry: First seen hook entry, such as ``{"id": "ruff", "args": [...]}``.
    :ivar best_rev: Highest revision seen for this hook.
    :ivar count: Number of repositories that contain this hook.
    :ivar source_files: Files that define this hook.
    :ivar all_entries: Every seen hook entry, one per repository.
    """

    repo_url: str
    hook_id: str
    hook_entry: dict[str, object]
    best_rev: str
    count: int
    source_files: list[Path] = field(default_factory=list)
    all_entries: list[dict[str, object]] = field(default_factory=list)
