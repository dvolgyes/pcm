"""Select source levels for updates."""

from types import MappingProxyType

from pre_commit_manager.models import SourceLevel

_LEVELS: MappingProxyType[str, tuple[SourceLevel, ...]] = MappingProxyType(
    {
        "all": (SourceLevel.CENTRAL, SourceLevel.PROJECT, SourceLevel.LOCAL),
        "central": (SourceLevel.CENTRAL,),
        "project": (SourceLevel.PROJECT,),
        "local": (SourceLevel.LOCAL,),
    }
)


def selected_levels(names: tuple[str, ...]) -> set[SourceLevel]:
    """Return the source levels for level names; no names selects all levels."""
    return {level for name in names or ("all",) for level in _LEVELS[name]}
