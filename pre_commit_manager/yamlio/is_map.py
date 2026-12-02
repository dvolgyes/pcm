"""Narrow parsed YAML values to mappings."""

from typing import TypeGuard


def is_map(value: object) -> TypeGuard[dict[str, object]]:
    """Return whether a parsed YAML value is a mapping."""
    return isinstance(value, dict)
