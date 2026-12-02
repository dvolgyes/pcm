"""Variant analysis for hook configuration merging."""

from pre_commit_manager.variants.collect import collect_variants
from pre_commit_manager.variants.editor import format_editor_content
from pre_commit_manager.variants.frequent import pick_most_frequent
from pre_commit_manager.variants.hook_variants import HookVariants
from pre_commit_manager.variants.longest import pick_longest
from pre_commit_manager.variants.match import is_perfect_match
from pre_commit_manager.variants.merge import merge_hook_entry
from pre_commit_manager.variants.parse import parse_editor_result
from pre_commit_manager.variants.property_variant import PropertyVariant
from pre_commit_manager.variants.summary import format_variant_summary

__all__ = [
    "HookVariants",
    "PropertyVariant",
    "collect_variants",
    "format_editor_content",
    "format_variant_summary",
    "is_perfect_match",
    "merge_hook_entry",
    "parse_editor_result",
    "pick_longest",
    "pick_most_frequent",
]
