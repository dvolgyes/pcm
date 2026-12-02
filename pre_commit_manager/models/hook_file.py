"""Hook files read from one source level."""

from dataclasses import dataclass
from pathlib import Path

from pre_commit_manager.models.source_level import SourceLevel


@dataclass(frozen=True)
class HookFile:
    """A single hook file from one of the three source levels.

    :ivar path: Location of the hook file.
    :ivar source: Source level that holds the file.
    :ivar priority: Three-digit filename priority.
    :ivar name: Full filename stem, such as ``050_ruff``.
    :ivar is_disable: Whether the file is a ``.DISABLE`` marker.
    :ivar content: Raw YAML text; empty for ``.DISABLE`` files.
    """

    path: Path
    source: SourceLevel
    priority: int
    name: str
    is_disable: bool
    content: str
