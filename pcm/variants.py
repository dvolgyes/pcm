"""Pure variant analysis logic for hook configuration merging."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ruamel.yaml import YAML


class _MissingPropertyValue:
    """Marker for a property absent from a hook entry."""

    def __repr__(self) -> str:
        return "<missing>"


_MISSING_PROPERTY = _MissingPropertyValue()
_MISSING_REPR = repr(_MISSING_PROPERTY)


@dataclass(frozen=True)
class PropertyVariant:
    """A single property that differs across hook entries."""

    property_name: str
    values: list[tuple[str, int]]  # (repr'd value, count) sorted by count desc
    most_frequent: object  # value with highest count
    longest: object  # longest str/list or highest number


@dataclass(frozen=True)
class HookVariants:
    """Variant analysis result for a (repo_url, hook_id) pair."""

    repo_url: str
    hook_id: str
    entries: list[dict[str, Any]]  # distinct hook_entry dicts
    entry_counts: list[int]  # count per distinct entry
    differing_properties: list[PropertyVariant]
    common_properties: dict[str, Any]  # properties identical across all entries


def _canonical(obj: object) -> str:
    """Canonical JSON string for comparison."""
    return json.dumps(obj, sort_keys=True)


def _is_missing_property(value: object) -> bool:
    """Return whether a variant value represents an absent property."""
    return value is _MISSING_PROPERTY


def _format_variant_value(value_repr: str) -> str:
    """Format a variant value for human-facing output."""
    if value_repr == _MISSING_REPR:
        return "(not set)"
    return value_repr


def pick_most_frequent(values: list[tuple[str, int]]) -> str:
    """Return the value with the highest count; ties go to first seen."""
    return max(values, key=lambda x: x[1])[0]


def pick_longest(values: list[tuple[str, int]]) -> str:
    """Return the longest value (by string length); fallback to first."""
    return max(values, key=lambda x: len(x[0]))[0]


def _count_distinct_entries(
    all_entries: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[int]]:
    """Return distinct entries and counts sorted by frequency."""
    canonical_counts: dict[str, int] = {}
    canonical_to_entry: dict[str, dict[str, Any]] = {}
    for entry in all_entries:
        compare = {k: v for k, v in entry.items() if k != "id"}
        key = _canonical(compare)
        canonical_counts[key] = canonical_counts.get(key, 0) + 1
        if key not in canonical_to_entry:
            canonical_to_entry[key] = entry

    # Build distinct entries sorted by count desc
    sorted_keys = sorted(
        canonical_counts, key=lambda k: canonical_counts[k], reverse=True
    )
    entries = [canonical_to_entry[k] for k in sorted_keys]
    entry_counts = [canonical_counts[k] for k in sorted_keys]
    return entries, entry_counts


def _property_keys(all_entries: list[dict[str, Any]]) -> set[str]:
    """Return hook property keys excluding the hook id."""
    all_keys: set[str] = set()
    for entry in all_entries:
        all_keys.update(k for k in entry if k != "id")
    return all_keys


def _count_property_values(
    prop_key: str, all_entries: list[dict[str, Any]]
) -> tuple[dict[str, int], dict[str, object]]:
    """Return repr counts and original values for one property."""
    value_counts: dict[str, int] = {}
    value_originals: dict[str, object] = {}
    for entry in all_entries:
        val = entry.get(prop_key, _MISSING_PROPERTY)
        val_repr = repr(val)
        value_counts[val_repr] = value_counts.get(val_repr, 0) + 1
        if val_repr not in value_originals:
            value_originals[val_repr] = val
    return value_counts, value_originals


def _is_common_property(
    value_counts: dict[str, int], value_originals: dict[str, object]
) -> bool:
    """Return whether a property is present and identical across entries."""
    return len(value_counts) == 1 and not any(
        _is_missing_property(value_originals[r]) for r in value_counts
    )


def _property_variant(
    prop_key: str, value_counts: dict[str, int], value_originals: dict[str, object]
) -> PropertyVariant:
    """Build a differing property variant from counted values."""
    sorted_values = sorted(value_counts.items(), key=lambda x: x[1], reverse=True)
    most_freq = value_originals[pick_most_frequent(sorted_values)]
    longest_repr = pick_longest(sorted_values)
    longest_val = value_originals[longest_repr]
    return PropertyVariant(
        property_name=prop_key,
        values=sorted_values,
        most_frequent=most_freq,
        longest=longest_val,
    )


def _split_properties(
    all_entries: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[PropertyVariant]]:
    """Return common and differing properties across entries."""

    common_properties: dict[str, Any] = {}
    differing: list[PropertyVariant] = []
    for prop_key in sorted(_property_keys(all_entries)):
        value_counts, value_originals = _count_property_values(prop_key, all_entries)
        if _is_common_property(value_counts, value_originals):
            only_repr = next(iter(value_counts))
            common_properties[prop_key] = value_originals[only_repr]
        else:
            differing.append(_property_variant(prop_key, value_counts, value_originals))
    return common_properties, differing


def collect_variants(
    repo_url: str, hook_id: str, all_entries: list[dict[str, Any]]
) -> HookVariants:
    """Analyze variants for a (repo_url, hook_id) across all entries."""
    entries, entry_counts = _count_distinct_entries(all_entries)
    common_properties, differing = _split_properties(all_entries)

    return HookVariants(
        repo_url=repo_url,
        hook_id=hook_id,
        entries=entries,
        entry_counts=entry_counts,
        differing_properties=differing,
        common_properties=common_properties,
    )


def merge_hook_entry(
    hook_id: str, common: dict[str, Any], resolutions: Mapping[str, Any]
) -> dict[str, Any]:
    """Combine hook_id + common properties + resolved diffs into a final hook entry."""
    result: dict[str, Any] = {"id": hook_id}
    result.update(common)
    result.update(
        {
            property_name: value
            for property_name, value in resolutions.items()
            if not _is_missing_property(value)
        }
    )
    return result


def is_perfect_match(
    hook_entry: Mapping[str, Any], reference: Mapping[str, Any]
) -> bool:
    """Semantic equality ignoring key order."""
    return _canonical(hook_entry) == _canonical(reference)


def format_variant_summary(variants: HookVariants) -> str:
    """Human-readable summary of differences for display."""
    if not variants.differing_properties:
        return f"  {variants.hook_id}: all entries identical"

    lines = [f"  {variants.hook_id}: {len(variants.entries)} variants found"]
    for prop in variants.differing_properties:
        lines.append(f"    {prop.property_name}:")
        for val_repr, count in prop.values:
            lines.append(f"      {_format_variant_value(val_repr)} (x{count})")
    return "\n".join(lines)


def format_editor_content(prop: PropertyVariant) -> str:
    """Text for click.edit() showing options with comment annotations."""
    lines = [f"# Property: {prop.property_name}"]
    lines.append("# Uncomment or edit the value you want to keep.")
    lines.append("# Lines starting with # are ignored.")
    lines.append("")
    for val_repr, count in prop.values:
        lines.append(f"# Option (x{count}): {_format_variant_value(val_repr)}")
    lines.append("")
    lines.append("# Write the final YAML value below:")
    lines.append("")
    return "\n".join(lines)


def parse_editor_result(text: str) -> object:
    """Parse editor output: strip comment lines, parse remaining as YAML."""
    if not text or not text.strip():
        return None

    # Strip comment lines
    content_lines = [
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    ]
    content = "\n".join(content_lines).strip()

    if not content:
        return None

    yaml = YAML()
    return yaml.load(content)
