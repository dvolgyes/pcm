"""Create configured round-trip YAML codecs."""

from ruamel.yaml import YAML

from pre_commit_manager.yamlio.codec import Codec


def make_codec(
    *,
    width: int | None = None,
    indent: tuple[int, int, int] | None = None,
    explicit_start: bool = False,
    preserve_quotes: bool = False,
    flow_leaves: bool = False,
) -> Codec:
    """Return a round-trip codec.

    Args:
        width: Preferred maximum line width; ``None`` keeps the library default.
        indent: Mapping indent, sequence indent, and sequence dash offset.
        explicit_start: Emit a leading ``---`` document marker.
        preserve_quotes: Keep the original scalar quoting on round trips.
        flow_leaves: Emit collections of scalars in compact flow style.
    """
    yaml = YAML()
    if width is not None:
        yaml.width = width
    if indent is not None:
        yaml.map_indent, yaml.sequence_indent, yaml.sequence_dash_offset = indent
    yaml.explicit_start = explicit_start
    yaml.preserve_quotes = preserve_quotes
    if flow_leaves:
        yaml.default_flow_style = None
    codec: Codec = yaml
    return codec
