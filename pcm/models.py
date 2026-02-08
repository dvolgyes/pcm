"""Data models for PCM hook resolution."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class SourceLevel(Enum):

    """Source levels for hook file directories."""

    CENTRAL = "central"
    PROJECT = "project"
    LOCAL = "local"

    @property
    def priority_rank(self) -> int:
        """Lower rank = processed first (overridden by higher)."""
        return {
            SourceLevel.CENTRAL: 0,
            SourceLevel.PROJECT: 1,
            SourceLevel.LOCAL: 2,
        }[self]


@dataclass(frozen=True)
class HookFile:

    """A single hook file from one of the three source levels."""

    path: Path
    source: SourceLevel
    priority: int
    name: str  # full stem e.g. "050_ruff"
    is_disable: bool
    content: str  # raw YAML, empty for DISABLE files


@dataclass(frozen=True)
class ResolvedHook:

    """Final resolved hook after layered override processing."""

    name: str  # full stem
    priority: int
    source: SourceLevel
    filename: str  # original filename for provenance
    yaml_content: str
    disabled: bool
    also_in: list[str] = field(default_factory=list)
