"""Verify repository release comparison policy."""

import pytest

from pre_commit_manager.release_comparison import is_newer_release


@pytest.mark.parametrize(
    ("current", "candidate", "expected"),
    [
        ("4.2.2", "4.2.2", False),
        ("v4.2.2", "4.2.2", False),
        ("4.2.2", "4.1.0", False),
        ("4.2.2", "4.3.0", True),
        ("untagged-deadbeef", "4.2.2", True),
        ("commit-sha", "release-name", True),
    ],
)
def test_release_comparison_policy(
    current: str, candidate: str, *, expected: bool
) -> None:
    """Accept only changed candidates without a detectable downgrade."""
    assert is_newer_release(current, candidate) is expected
