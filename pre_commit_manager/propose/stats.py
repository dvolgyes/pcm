"""Occurrence statistics of one proposed hook."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class HookStats:
    """Mutable accumulation for a proposed hook key.

    :ivar hook_entry: First seen hook entry.
    :ivar all_entries: Every seen hook entry.
    :ivar revs: Every non-empty revision seen.
    :ivar repos: Names of repositories that contain the hook.
    :ivar source_files: Files that define the hook.
    """

    hook_entry: dict[str, object]
    all_entries: list[dict[str, object]] = field(default_factory=list)
    revs: list[str] = field(default_factory=list)
    repos: set[str] = field(default_factory=set)
    source_files: list[Path] = field(default_factory=list)
