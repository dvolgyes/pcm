"""Decide all hook proposals of one repository URL."""

from loguru import logger

from pre_commit_manager.propose import (
    RepoProposal,
    load_existing_hook_ids,
    merge_hooks_into_file,
)
from pre_commit_manager.propose_command.hook import decide_hook


def decide_group(
    number: int, group: RepoProposal, *, accept_all: bool, merge_variants: bool
) -> None:
    """Prompt for every new hook of a proposal group and write the accepted ones."""
    existing = load_existing_hook_ids(group.target_path)
    accepted: list[dict[str, object]] = []
    index = 0
    for proposal in group.hooks:
        if proposal.hook_id in existing:
            logger.info(
                f"  Already exists: {proposal.hook_id} in {group.target_path.name}"
            )
            continue

        index += 1
        logger.info(
            f"  Proposal #{number}: {proposal.hook_id}, {index} of {len(group.hooks)}, "
            + f"({proposal.repo_url}) - found in {proposal.count} repos, "
            + f"best rev: {proposal.best_rev}"
        )
        entry = decide_hook(
            proposal, accept_all=accept_all, merge_variants=merge_variants
        )
        if entry is not None:
            accepted.append(entry)

    if accepted:
        merge_hooks_into_file(
            group.target_path, group.repo_url, group.best_rev, accepted
        )
        logger.info(f"  Wrote: {group.target_path}")
