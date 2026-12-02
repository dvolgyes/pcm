"""Apply the chosen action to one hook proposal."""

from loguru import logger

from pre_commit_manager.propose import (
    HookProposal,
    delete_hook_from_file,
    delete_hook_if_matches,
)


def _delete_matching(proposal: HookProposal, entry: dict[str, object]) -> None:
    """Delete source hooks that match the accepted entry."""
    for src in proposal.source_files:
        if delete_hook_if_matches(src, proposal.repo_url, proposal.hook_id, entry):
            logger.info(f"  Deleted matching {proposal.hook_id} from {src}")


def _delete_all(proposal: HookProposal) -> None:
    """Delete all source hooks of a proposal."""
    for src in proposal.source_files:
        if delete_hook_from_file(src, proposal.repo_url, proposal.hook_id):
            logger.info(f"  Deleted {proposal.hook_id} from {src}")


def apply_action(proposal: HookProposal, entry: dict[str, object], action: str) -> None:
    """Apply the deletion side effects of a proposal action."""
    if action == "ya":
        _delete_matching(proposal, entry)
    elif action in {"yp", "d"}:
        _delete_all(proposal)
    elif action == "n":
        logger.info(f"  Skipped: {proposal.hook_id}")
