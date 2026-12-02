"""Hook proposals grouped by repository URL."""

from dataclasses import dataclass
from pathlib import Path

from pre_commit_manager.propose.hook_proposal import HookProposal


@dataclass(frozen=True)
class RepoProposal:
    """A grouped proposal: all qualifying hooks from the same repo URL.

    :ivar repo_url: Repository URL shared by the hooks.
    :ivar best_rev: Highest revision seen across the hooks.
    :ivar hooks: Qualifying hook proposals, sorted by hook id.
    :ivar target_path: Central file to write, ``999_detected_{slug}.yaml``.
    """

    repo_url: str
    best_rev: str
    hooks: list[HookProposal]
    target_path: Path
