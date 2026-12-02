"""Serialize the CI section for rendered configurations."""

from pre_commit_manager.yamlio.make import make_codec
from pre_commit_manager.yamlio.text import dump_text


def dump_ci_section(skips: dict[str, None], *, width: int) -> str:
    """Serialize the ci section with skip entries in compact list form."""
    codec = make_codec(width=width, indent=(2, 4, 2), flow_leaves=True)
    return dump_text(codec, {"ci": {"skip": list(skips)}}).rstrip("\n")
