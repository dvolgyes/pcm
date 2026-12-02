"""Prepare editor text for manual variant resolution."""

from pre_commit_manager.variants.missing import show_value
from pre_commit_manager.variants.property_variant import PropertyVariant


def format_editor_content(prop: PropertyVariant) -> str:
    """Text for click.edit() showing options with comment annotations."""
    lines = [
        f"# Property: {prop.property_name}",
        "# Uncomment or edit the value you want to keep.",
        "# Lines starting with # are ignored.",
        "",
    ]
    lines.extend(
        f"# Option (x{count}): {show_value(val_repr)}"
        for val_repr, count in prop.values
    )
    lines.extend(["", "# Write the final YAML value below:", ""])
    return "\n".join(lines)
