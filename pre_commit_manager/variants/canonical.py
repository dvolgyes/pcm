"""Canonical text form of YAML values."""

import json


def canonical(obj: object) -> str:
    """Return a key-order independent JSON string for comparison."""
    return json.dumps(obj, sort_keys=True)
