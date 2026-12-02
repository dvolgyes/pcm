"""Update the rev of one repo entry."""

_REVLESS = frozenset({"local", "meta"})


def update_entry_rev(entry: dict[str, object], new_rev: str) -> bool:
    """Set the rev of a repo entry and return whether it changed.

    ``local`` and ``meta`` entries lose any rev instead.
    """
    if entry.get("repo") in _REVLESS and "rev" in entry:
        del entry["rev"]
        return True

    if "rev" not in entry or str(entry["rev"]) == new_rev:
        return False

    entry["rev"] = new_rev
    return True
