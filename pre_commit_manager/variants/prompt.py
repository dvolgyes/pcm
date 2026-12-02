"""Resolve differing variant properties interactively."""

import click

from pre_commit_manager.choose import choose
from pre_commit_manager.variants.editor import format_editor_content
from pre_commit_manager.variants.hook_variants import HookVariants
from pre_commit_manager.variants.parse import parse_editor_result
from pre_commit_manager.variants.property_variant import PropertyVariant


def _resolve(strategy: str, prop: PropertyVariant) -> object:
    """Resolve one property by the chosen strategy.

    An empty or unparsable edit falls back to the most frequent value.
    """
    if strategy == "f":
        return prop.most_frequent
    if strategy == "l":
        return prop.longest

    edited = click.edit(format_editor_content(prop))
    if not edited:
        return prop.most_frequent

    parsed = parse_editor_result(edited)
    return prop.most_frequent if parsed is None else parsed


def prompt_resolutions(variants: HookVariants) -> dict[str, object]:
    """Prompt for a resolution strategy for every differing property."""
    resolutions: dict[str, object] = {}
    for prop in variants.differing_properties:
        strategy = choose(
            f"    {prop.property_name}: [f]requent / [l]ongest / [e]dit",
            ("f", "l", "e"),
            default="f",
        )
        resolutions[prop.property_name] = _resolve(strategy, prop)
    return resolutions
