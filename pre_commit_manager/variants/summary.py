"""Summarize hook variants for display."""

from pre_commit_manager.variants.hook_variants import HookVariants
from pre_commit_manager.variants.missing import show_value


def format_variant_summary(variants: HookVariants) -> str:
    """Human-readable summary of differences for display."""
    if not variants.differing_properties:
        return f"  {variants.hook_id}: all entries identical"

    lines = [f"  {variants.hook_id}: {len(variants.entries)} variants found"]
    for prop in variants.differing_properties:
        lines.append(f"    {prop.property_name}:")
        lines.extend(
            f"      {show_value(val_repr)} (x{count})"
            for val_repr, count in prop.values
        )
    return "\n".join(lines)
