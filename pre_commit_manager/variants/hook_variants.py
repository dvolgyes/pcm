"""Variant analysis results."""

from dataclasses import dataclass

from pre_commit_manager.variants.property_variant import PropertyVariant


@dataclass(frozen=True)
class HookVariants:
    """Variant analysis result for a (repo_url, hook_id) pair.

    :ivar repo_url: Repository URL of the hook.
    :ivar hook_id: Hook id.
    :ivar entries: Distinct hook entries, most frequent first.
    :ivar entry_counts: Occurrence count of each distinct entry.
    :ivar differing_properties: Properties whose values differ.
    :ivar common_properties: Properties identical across all entries.
    """

    repo_url: str
    hook_id: str
    entries: list[dict[str, object]]
    entry_counts: list[int]
    differing_properties: list[PropertyVariant]
    common_properties: dict[str, object]
