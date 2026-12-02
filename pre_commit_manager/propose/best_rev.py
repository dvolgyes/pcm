"""Select the highest revision."""

from itertools import groupby


def _version_key(rev: str) -> list[int]:
    """Return the numeric components of a revision string."""
    return [int("".join(run)) for digit, run in groupby(rev, str.isdigit) if digit]


def pick_best_rev(revs: list[str]) -> str:
    """Pick the highest version from a list of rev strings; empty when none."""
    return max(revs, key=_version_key) if revs else ""
