"""Hooks after layered override resolution."""

from dataclasses import dataclass, field

from pre_commit_manager.models.source_level import SourceLevel


@dataclass(frozen=True)
class ResolvedHook:
    """Final resolved hook after layered override processing.

    :ivar name: Full filename stem.
    :ivar priority: Three-digit filename priority.
    :ivar source: Source level of the winning file.
    :ivar filename: Original filename, for provenance comments.
    :ivar yaml_content: Raw YAML text of the winning file.
    :ivar disabled: Whether the winning file is a ``.DISABLE`` marker.
    :ivar also_in: Other source levels that define the same hook.
    """

    name: str
    priority: int
    source: SourceLevel
    filename: str
    yaml_content: str
    disabled: bool
    also_in: list[str] = field(default_factory=list)
