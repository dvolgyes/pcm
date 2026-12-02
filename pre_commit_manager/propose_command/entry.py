"""Choose the hook entry to promote."""

from loguru import logger

from pre_commit_manager.propose import HookProposal
from pre_commit_manager.variants import (
    HookVariants,
    collect_variants,
    format_variant_summary,
    merge_hook_entry,
)
from pre_commit_manager.variants.prompt import prompt_resolutions


def _resolutions(variants: HookVariants, *, accept_all: bool) -> dict[str, object]:
    """Resolve differing properties; accept_all picks the most frequent values."""
    if accept_all:
        return {
            prop.property_name: prop.most_frequent
            for prop in variants.differing_properties
        }
    return prompt_resolutions(variants)


def proposal_entry(
    proposal: HookProposal, *, accept_all: bool, merge_variants: bool
) -> dict[str, object]:
    """Return the hook entry to write for a proposal, merging variants if asked."""
    if not merge_variants or len(proposal.all_entries) <= 1:
        return proposal.hook_entry

    variants = collect_variants(
        proposal.repo_url, proposal.hook_id, proposal.all_entries
    )
    if not variants.differing_properties:
        return proposal.hook_entry

    logger.info(format_variant_summary(variants))
    return merge_hook_entry(
        proposal.hook_id,
        variants.common_properties,
        _resolutions(variants, accept_all=accept_all),
    )
