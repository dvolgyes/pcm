"""Normalize YAML document-start delimiters without reformatting content."""

from pathlib import Path


def _has_document_start(content: bytes) -> bool:
    """Return whether content starts with a YAML document delimiter."""
    body = content.removeprefix(b"\xef\xbb\xbf")
    first_line = body.split(b"\n", maxsplit=1)[0].removesuffix(b"\r")
    before_comment, separator, _ = first_line.partition(b"#")
    marker = before_comment.rstrip(b" \t")
    has_comment_spacing = not separator or before_comment != marker
    return marker == b"---" and has_comment_spacing


def ensure_yaml_document_start(yaml_file: Path | str, *, dry_run: bool = False) -> bool:
    """Add a leading YAML document delimiter when missing.

    Args:
        yaml_file: YAML file to inspect.
        dry_run: Report a needed change without writing it.

    Returns:
        Whether the file needs or received a document delimiter.
    """
    yaml_path = Path(yaml_file)
    content = yaml_path.read_bytes()
    if _has_document_start(content):
        return False
    if dry_run:
        return True

    byte_order_mark = b"\xef\xbb\xbf" if content.startswith(b"\xef\xbb\xbf") else b""
    body = content.removeprefix(byte_order_mark)
    _ = yaml_path.write_bytes(byte_order_mark + b"---\n" + body)
    return True
