"""Parse YAML text with the default round-trip codec."""

from pre_commit_manager.yamlio.make import make_codec


def load_text(text: str) -> object:
    """Return the parsed YAML document."""
    return make_codec().load(text)
