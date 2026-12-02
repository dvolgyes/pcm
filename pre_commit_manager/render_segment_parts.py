"""Append serialized repository segments to a rendered document."""

from pre_commit_manager.yamlio.codec import Codec
from pre_commit_manager.yamlio.text import dump_text


def append_segment_parts(
    parts: list[str],
    comment: str,
    entries: list[dict[str, object]],
    codec: Codec,
    *,
    has_prior: bool,
) -> bool:
    """Append one segment to the rendered parts and return prior-entry state.

    Each repo entry gets its own provenance comment; a segment without entries
    keeps only the comment.
    """
    if not entries:
        if has_prior:
            parts.append("")
        parts.append(f"  {comment}")
        return has_prior

    for entry in entries:
        if has_prior:
            parts.append("")
        parts.append(f"  {comment}")
        parts.append(dump_text(codec, [entry]).rstrip("\n"))
        has_prior = True
    return has_prior
