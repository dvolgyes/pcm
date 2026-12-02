"""Compare hook entries semantically."""

from collections.abc import Mapping

from pre_commit_manager.variants.canonical import canonical


def is_perfect_match(
    hook_entry: Mapping[str, object], reference: Mapping[str, object]
) -> bool:
    """Semantic equality ignoring key order."""
    return canonical(hook_entry) == canonical(reference)
