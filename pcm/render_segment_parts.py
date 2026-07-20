"""Append serialized repository segments to a rendered document."""

from typing import Any

from ruamel.yaml import YAML

from pcm.render_entry import dump_entry


def append_segment_parts(
    parts: list[str],
    comment: str,
    entries: list[dict[str, Any]],
    yaml: YAML,
    *,
    has_prior: bool,
) -> bool:
    """Append one segment to the rendered parts and return prior-entry state."""
    if not entries:
        if has_prior:
            parts.append("")
        parts.append(f"  {comment}")
        return has_prior

    for entry in entries:
        if has_prior:
            parts.append("")
        parts.append(f"  {comment}")
        parts.append(dump_entry(yaml, entry))
        has_prior = True
    return has_prior
