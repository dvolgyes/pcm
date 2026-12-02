"""Render resolved hooks into .pre-commit-config.yaml."""

from pre_commit_manager.hooks import sanitize_yaml_text
from pre_commit_manager.models import ResolvedHook
from pre_commit_manager.render_ci import add_ci_skip_entries
from pre_commit_manager.render_ci_section import dump_ci_section
from pre_commit_manager.render_segment_parts import append_segment_parts
from pre_commit_manager.render_segments import hook_segment
from pre_commit_manager.yamlio.make import make_codec

_HEADER = "---\n"
_WIDTH = 4096


def render_hooks(hooks: list[ResolvedHook]) -> str:
    """Render resolved hooks into a .pre-commit-config.yaml string."""
    codec = make_codec(width=_WIDTH, indent=(2, 4, 2))
    segments: list[tuple[str, list[dict[str, object]]]] = []
    skips: dict[str, None] = {}
    for h in hooks:
        loaded = None if h.disabled else codec.load(sanitize_yaml_text(h.yaml_content))
        add_ci_skip_entries(skips, loaded)
        segments.append(hook_segment(h, loaded))

    parts = [_HEADER, dump_ci_section(skips, width=_WIDTH), "", "repos:"]
    has_prior = False
    for comment, entries in segments:
        has_prior = append_segment_parts(
            parts, comment, entries, codec, has_prior=has_prior
        )
    return "\n".join(parts) + "\n"
