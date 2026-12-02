"""Marker for a property absent from a hook entry."""

from typing import Final

MISSING: Final = object()
_MISSING_REPR: Final = repr(MISSING)


def show_value(value_repr: str) -> str:
    """Format a variant value repr for human-facing output."""
    if value_repr == _MISSING_REPR:
        return "(not set)"
    return value_repr
