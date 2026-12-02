"""Normalize hook file content for comparison."""


def normalize(content: str) -> str:
    """Collapse all whitespace runs to single spaces."""
    return " ".join(content.split())
