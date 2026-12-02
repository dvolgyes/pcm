"""Accumulate hook occurrences from YAML sources."""

from pathlib import Path

from pre_commit_manager.propose.stats import HookStats
from pre_commit_manager.yamlio.hook_entries import hook_entries
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def _scan_entry(
    seen: dict[tuple[str, str], HookStats],
    keys: set[tuple[str, str]],
    entry: dict[str, object],
    *,
    repo_name: str,
    source_file: Path,
) -> None:
    """Record the hooks of one repo entry, once per repository."""
    if "repo" not in entry:
        return

    repo_url = str(entry["repo"])
    rev = str(entry.get("rev", ""))
    for hook in hook_entries(entry):
        key = (repo_url, str(hook.get("id", "")))
        if "id" not in hook or key in keys:
            continue
        keys.add(key)
        stats = seen.setdefault(key, HookStats(hook_entry=hook.copy()))
        stats.all_entries.append(hook.copy())
        stats.repos.add(repo_name)
        if rev:
            stats.revs.append(rev)
        stats.source_files.append(source_file)


def scan_repo(
    seen: dict[tuple[str, str], HookStats],
    repo_name: str,
    sources: list[tuple[str, Path]],
) -> None:
    """Record hook occurrences of one repository into ``seen``.

    Each ``(repo_url, hook_id)`` counts once per repository.
    """
    keys: set[tuple[str, str]] = set()
    for content, source_file in sources:
        for entry in repo_entries(load_text(content)):
            _scan_entry(seen, keys, entry, repo_name=repo_name, source_file=source_file)
