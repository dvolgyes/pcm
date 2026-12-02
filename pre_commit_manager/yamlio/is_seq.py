"""Narrow parsed YAML values to sequences."""

from typing import TypeGuard


def is_seq(value: object) -> TypeGuard[list[object]]:
    """Return whether a parsed YAML value is a sequence."""
    return isinstance(value, list)
