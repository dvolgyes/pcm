"""Compare current and candidate repository releases."""

from pre_commit_manager.release_versions import parse_release_version


def is_newer_release(current_rev: str, candidate_rev: str) -> bool:
    """Accept a changed candidate unless version ordering proves no upgrade."""
    if current_rev == candidate_rev:
        return False
    current = parse_release_version(current_rev, stable_only=False)
    candidate = parse_release_version(candidate_rev, stable_only=False)
    if current is None or candidate is None:
        return True
    return bool(candidate > current)
