"""Find redundant and variant hook files across source levels."""

from pre_commit_manager.simplify.redundant import find_redundant_hooks
from pre_commit_manager.simplify.variant import find_variant_hooks

__all__ = ["find_redundant_hooks", "find_variant_hooks"]
