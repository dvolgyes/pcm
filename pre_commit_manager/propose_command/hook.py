"""Decide one hook proposal."""

from pre_commit_manager.choose import choose
from pre_commit_manager.propose import HookProposal
from pre_commit_manager.propose_command.action import apply_action
from pre_commit_manager.propose_command.entry import proposal_entry

_ACCEPT = frozenset({"y", "ya", "yp"})
_OPTIONS = (
    "[y]es/[n]o/[ya] yes+delete matches/" + "[yp] yes+delete all/[d] delete everywhere"
)


def _action(hook_id: str, *, accept_all: bool) -> str:
    """Return the selected action for a hook proposal."""
    if accept_all:
        return "y"
    return choose(
        f"  Accept {hook_id}? {_OPTIONS}", ("y", "n", "ya", "yp", "d"), default="y"
    )


def decide_hook(
    proposal: HookProposal, *, accept_all: bool, merge_variants: bool
) -> dict[str, object] | None:
    """Prompt for one hook proposal and apply its deletion side effects.

    Returns:
        The hook entry to promote, or ``None`` when the proposal is not accepted.
    """
    entry = proposal_entry(
        proposal, accept_all=accept_all, merge_variants=merge_variants
    )
    action = _action(proposal.hook_id, accept_all=accept_all)
    apply_action(proposal, entry, action)
    return entry if action in _ACCEPT else None
