"""Validate collected hook files."""

from types import MappingProxyType

from pre_commit_manager.models import HookFile, SourceLevel

_PRIORITY_RANGES: MappingProxyType[SourceLevel, tuple[int, int]] = MappingProxyType(
    {
        SourceLevel.CENTRAL: (0, 999),
        SourceLevel.PROJECT: (0, 999),
        SourceLevel.LOCAL: (0, 999),
    }
)


def validate_hooks(hooks: list[HookFile]) -> None:
    """Validate hooks: check priority ranges and same-level conflicts.

    Raises:
        ValueError: A priority is out of range, or one level has both a
            ``.yaml`` and a ``.DISABLE`` file for the same hook.
    """
    for h in hooks:
        lo, hi = _PRIORITY_RANGES[h.source]
        if not lo <= h.priority <= hi:
            msg = (
                f"Hook {h.path.name!r}: priority {h.priority} "
                f"out of range [{lo}, {hi}] for {h.source.value}"
            )
            raise ValueError(msg)

    seen: dict[tuple[str, SourceLevel], HookFile] = {}
    for h in hooks:
        key = (h.name, h.source)
        if key in seen and seen[key].is_disable != h.is_disable:
            msg = (
                f"Conflict: {h.name!r} has both .yaml and .DISABLE "
                f"at {h.source.value} level"
            )
            raise ValueError(msg)
        seen[key] = h
