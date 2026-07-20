"""Serialize individual repository entries for rendered configurations."""

import io
from typing import Any

from ruamel.yaml import YAML


def _dump_entry(yaml: YAML, entry: dict[str, Any]) -> str:
    """Serialize a single repo entry as a YAML list item."""
    buf = io.StringIO()
    yaml.dump([entry], buf)
    return buf.getvalue().rstrip("\n")
