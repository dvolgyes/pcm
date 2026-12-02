"""Pick the most frequent variant value."""


def pick_most_frequent(values: list[tuple[str, int]]) -> str:
    """Return the value with the highest count; ties go to first seen."""
    return max(values, key=lambda x: x[1])[0]
