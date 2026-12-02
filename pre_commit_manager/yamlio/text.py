"""Serialize YAML documents to strings."""

import io

from pre_commit_manager.yamlio.codec import Codec


def dump_text(codec: Codec, data: object) -> str:
    """Return the serialized document."""
    buf = io.StringIO()
    _ = codec.dump(data, buf)
    return buf.getvalue()
