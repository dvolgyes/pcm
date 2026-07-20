"""Build repository segments for rendered configurations."""

from typing import Any

from ruamel.yaml import YAML

from pcm.models import ResolvedHook
from pcm.render_entry import _dump_entry
from pcm.yaml_entries import repo_entries_from_loaded


def _hook_segment(
    hook: ResolvedHook, loaded: object
) -> tuple[str, list[dict[str, Any]]]:
    """Build one rendered segment comment and its repo entries."""
    also = f" (also in: {', '.join(hook.also_in)})" if hook.also_in else ""
    if hook.disabled:
        return f"# DISABLED: {hook.name} from {hook.source.value}{also}", []

    comment = f"# Source: {hook.filename} [{hook.source.value}]{also}"
    entries = repo_entries_from_loaded(loaded)
    for entry in entries:
        if entry.get("repo") in {"local", "meta"}:
            entry.pop("rev", None)
    return comment, entries


def _append_segment_parts(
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
        parts.append(_dump_entry(yaml, entry))
        has_prior = True
    return has_prior
