"""Source levels of hook file directories."""

from enum import Enum


class SourceLevel(Enum):
    """Source levels for hook file directories."""

    CENTRAL = "central"  # prr: noqa: PRR017
    PROJECT = "project"  # prr: noqa: PRR017
    LOCAL = "local"  # prr: noqa: PRR017

    @property
    def priority_rank(self) -> int:
        """Lower rank = processed first (overridden by higher)."""
        return {
            SourceLevel.CENTRAL: 0,
            SourceLevel.PROJECT: 1,
            SourceLevel.LOCAL: 2,
        }[self]
