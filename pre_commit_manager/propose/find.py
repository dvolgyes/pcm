"""Find hooks common to many repositories."""

from collections import defaultdict
from pathlib import Path

from pre_commit_manager.propose.best_rev import pick_best_rev
from pre_commit_manager.propose.hook_proposal import HookProposal
from pre_commit_manager.propose.repo_proposal import RepoProposal
from pre_commit_manager.propose.scan import scan_repo
from pre_commit_manager.propose.slug import extract_repo_slug
from pre_commit_manager.propose.stats import HookStats


def _group(
    seen: dict[tuple[str, str], HookStats], min_count: int
) -> tuple[dict[str, list[HookProposal]], dict[str, list[str]]]:
    """Return qualifying hook proposals and all their revisions per repo URL."""
    groups: dict[str, list[HookProposal]] = defaultdict(list)
    revs: dict[str, list[str]] = defaultdict(list)
    for (repo_url, hook_id), stats in seen.items():
        if len(stats.repos) < min_count:
            continue
        revs[repo_url].extend(stats.revs)
        groups[repo_url].append(
            HookProposal(
                repo_url=repo_url,
                hook_id=hook_id,
                hook_entry=stats.hook_entry,
                best_rev=pick_best_rev(stats.revs),
                count=len(stats.repos),
                source_files=stats.source_files,
                all_entries=stats.all_entries,
            )
        )
    return groups, revs


def find_hook_proposals(
    repo_contents: dict[str, list[tuple[str, Path]]],
    config_dir: Path,
    *,
    min_count: int = 3,
) -> list[RepoProposal]:
    """Find individual hooks appearing in >= min_count repos.

    Args:
        repo_contents: Maps a repo name to ``(YAML content, source file)`` pairs.
            Each content is a hook file or a ``.pre-commit-config.yaml``.
        config_dir: Central directory that receives the proposal files.
        min_count: Minimum number of repositories that must contain a hook.

    Returns:
        Proposals grouped by repo URL, most common first.
    """
    seen: dict[tuple[str, str], HookStats] = {}
    for repo_name, sources in repo_contents.items():
        scan_repo(seen, repo_name, sources)

    groups, revs = _group(seen, min_count)
    results = [
        RepoProposal(
            repo_url=repo_url,
            best_rev=pick_best_rev(revs[repo_url]),
            hooks=sorted(hooks, key=lambda h: h.hook_id),
            target_path=config_dir / f"999_detected_{extract_repo_slug(repo_url)}.yaml",
        )
        for repo_url, hooks in groups.items()
    ]
    results.sort(key=lambda r: sum(h.count for h in r.hooks), reverse=True)
    return results
