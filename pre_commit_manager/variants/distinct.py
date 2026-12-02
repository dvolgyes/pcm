"""Count distinct hook entries."""

from pre_commit_manager.variants.canonical import canonical


def count_distinct(
    all_entries: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[int]]:
    """Return distinct entries and their counts, most frequent first.

    Entries that differ only in ``id`` count as the same entry.
    """
    counts: dict[str, int] = {}
    firsts: dict[str, dict[str, object]] = {}
    for entry in all_entries:
        key = canonical({k: v for k, v in entry.items() if k != "id"})
        counts[key] = counts.get(key, 0) + 1
        _ = firsts.setdefault(key, entry)

    keys = sorted(counts, key=lambda k: counts[k], reverse=True)
    return [firsts[k] for k in keys], [counts[k] for k in keys]
