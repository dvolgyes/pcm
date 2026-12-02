"""Detect common hooks across repos and propose promoting them to central config."""

from pre_commit_manager.propose.delete import delete_hook_from_file
from pre_commit_manager.propose.delete_match import delete_hook_if_matches
from pre_commit_manager.propose.find import find_hook_proposals
from pre_commit_manager.propose.hook_proposal import HookProposal
from pre_commit_manager.propose.ids import load_existing_hook_ids
from pre_commit_manager.propose.merge import merge_hooks_into_file
from pre_commit_manager.propose.repo_proposal import RepoProposal
from pre_commit_manager.propose.slug import extract_repo_slug

__all__ = [
    "HookProposal",
    "RepoProposal",
    "delete_hook_from_file",
    "delete_hook_if_matches",
    "extract_repo_slug",
    "find_hook_proposals",
    "load_existing_hook_ids",
    "merge_hooks_into_file",
]
