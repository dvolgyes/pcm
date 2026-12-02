"""Write rendered configuration files."""

from pathlib import Path


def write_config(target: Path | str, content: str) -> None:
    """Write rendered config to disk."""
    _ = Path(target).write_text(content, encoding="utf-8")
