"""Build one differing property variant."""

from pre_commit_manager.variants.frequent import pick_most_frequent
from pre_commit_manager.variants.longest import pick_longest
from pre_commit_manager.variants.property_variant import PropertyVariant


def property_variant(
    key: str, counts: dict[str, int], originals: dict[str, object]
) -> PropertyVariant:
    """Build a differing property variant from counted values."""
    sorted_values = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    return PropertyVariant(
        property_name=key,
        values=sorted_values,
        most_frequent=originals[pick_most_frequent(sorted_values)],
        longest=originals[pick_longest(sorted_values)],
    )
