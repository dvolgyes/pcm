"""Count the values of one hook property."""

from pre_commit_manager.variants.missing import MISSING


def count_values(
    key: str, all_entries: list[dict[str, object]]
) -> tuple[dict[str, int], dict[str, object]]:
    """Return repr counts and first original values for one property.

    An absent property counts as the ``MISSING`` marker.
    """
    counts: dict[str, int] = {}
    originals: dict[str, object] = {}
    for entry in all_entries:
        val = entry.get(key, MISSING)
        val_repr = repr(val)
        counts[val_repr] = counts.get(val_repr, 0) + 1
        _ = originals.setdefault(val_repr, val)
    return counts, originals
