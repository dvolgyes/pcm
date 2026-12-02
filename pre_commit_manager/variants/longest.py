"""Pick the longest variant value."""


def pick_longest(values: list[tuple[str, int]]) -> str:
    """Return the longest value (by string length); fallback to first."""
    return max(values, key=lambda x: len(x[0]))[0]
