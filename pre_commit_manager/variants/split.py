"""Split hook properties into common and differing ones."""

from pre_commit_manager.variants.missing import MISSING
from pre_commit_manager.variants.property_variant import PropertyVariant
from pre_commit_manager.variants.values import count_values
from pre_commit_manager.variants.variant import property_variant


def _property_keys(all_entries: list[dict[str, object]]) -> set[str]:
    """Return hook property keys excluding the hook id."""
    return {k for entry in all_entries for k in entry if k != "id"}


def _is_common(counts: dict[str, int], originals: dict[str, object]) -> bool:
    """Return whether a property is present and identical across entries."""
    return len(counts) == 1 and all(originals[r] is not MISSING for r in counts)


def split_properties(
    all_entries: list[dict[str, object]],
) -> tuple[dict[str, object], list[PropertyVariant]]:
    """Return common and differing properties across entries."""
    common: dict[str, object] = {}
    differing: list[PropertyVariant] = []
    for key in sorted(_property_keys(all_entries)):
        counts, originals = count_values(key, all_entries)
        if _is_common(counts, originals):
            common[key] = originals[next(iter(counts))]
        else:
            differing.append(property_variant(key, counts, originals))
    return common, differing
