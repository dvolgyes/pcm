"""Detect common hooks across repos and propose promoting them to central config."""

import io
import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from pcm.variants import is_perfect_match
from pcm.yaml_entries import (
    hook_entries_from_repo,
    is_repos_mapping,
    repo_entries_from_loaded,
    repo_entries_object,
)


@dataclass(frozen=True)
class HookProposal:
    """A single hook proposed for promotion to central config."""

    repo_url: str
    hook_id: str
    hook_entry: dict[
        str, Any
    ]  # individual hook dict, e.g. {"id": "ruff", "args": [...]}
    best_rev: str
    count: int  # repos containing this (repo_url, hook_id)
    source_files: list[Path] = field(default_factory=list)
    all_entries: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class RepoProposal:
    """A grouped proposal: all qualifying hooks from the same repo URL."""

    repo_url: str
    best_rev: str
    hooks: list[HookProposal]
    target_path: Path  # 999_detected_{user}_{project}.yaml


@dataclass
class _HookStats:
    """Mutable accumulation for a proposed hook key."""

    hook_entry: dict[str, Any]
    all_entries: list[dict[str, Any]] = field(default_factory=list)
    revs: list[str] = field(default_factory=list)
    repos: set[str] = field(default_factory=set)
    source_files: list[Path] = field(default_factory=list)


def extract_repo_slug(repo_url: str) -> str:
    """Extract a slug from a repo URL for use in filenames.

    https://github.com/pre-commit/pre-commit-hooks -> pre-commit_pre-commit-hooks
    """
    # Strip trailing slashes and .git suffix
    url = repo_url.rstrip("/")
    url = url.removesuffix(".git")
    # Take last two path segments (user/project)
    parts = url.rsplit("/", 2)
    if len(parts) >= 3:
        return f"{parts[-2]}_{parts[-1]}"
    if len(parts) == 2:
        return parts[-1]
    return url


def _pick_best_rev(revs: list[str]) -> str:
    """Pick the highest version from a list of rev strings."""

    def _version_key(rev: str) -> list[int]:
        digits = re.findall(r"\d+", rev)
        return [int(d) for d in digits]

    return max(revs, key=_version_key)


def _hook_stats(hook: dict[str, Any]) -> _HookStats:
    """Create stats for the first occurrence of a hook."""
    return _HookStats(hook_entry=dict(hook))


def _record_seen_hook(
    seen: dict[tuple[str, str], _HookStats],
    key: tuple[str, str],
    hook: dict[str, Any],
    repo_name: str,
    rev: str,
    source_file: Path,
) -> None:
    """Record one unique hook occurrence for one repository."""
    stats = seen.setdefault(key, _hook_stats(hook))
    stats.all_entries.append(dict(hook))
    stats.repos.add(repo_name)
    if rev:
        stats.revs.append(rev)
    stats.source_files.append(source_file)


def _scan_repo_entry(
    seen: dict[tuple[str, str], _HookStats],
    repo_keys_seen: set[tuple[str, str]],
    repo_name: str,
    source_file: Path,
    entry: dict[str, Any],
) -> None:
    """Scan one YAML repo entry into hook proposal stats."""
    if "repo" not in entry:
        return

    repo_url = str(entry["repo"])
    rev = str(entry.get("rev", ""))
    for hook in hook_entries_from_repo(entry):
        if "id" not in hook:
            continue
        hook_id = str(hook["id"])
        key = (repo_url, hook_id)
        if key in repo_keys_seen:
            continue
        repo_keys_seen.add(key)
        _record_seen_hook(seen, key, hook, repo_name, rev, source_file)


def _scan_content_pair(
    yaml: YAML,
    seen: dict[tuple[str, str], _HookStats],
    repo_keys_seen: set[tuple[str, str]],
    repo_name: str,
    content: str,
    source_file: Path,
) -> None:
    """Scan one YAML source file into hook proposal stats."""
    loaded = yaml.load(content)
    for entry in repo_entries_from_loaded(loaded):
        _scan_repo_entry(seen, repo_keys_seen, repo_name, source_file, entry)


def _append_qualifying_proposal(
    repo_groups: dict[str, list[HookProposal]],
    rev_by_repo: dict[str, list[str]],
    repo_url: str,
    hook_id: str,
    stats: _HookStats,
    min_count: int,
) -> None:
    """Append a hook proposal when its repository count reaches the threshold."""
    if len(stats.repos) < min_count:
        return

    best_rev = _pick_best_rev(stats.revs) if stats.revs else ""
    rev_by_repo[repo_url].extend(stats.revs)
    repo_groups[repo_url].append(
        HookProposal(
            repo_url=repo_url,
            hook_id=hook_id,
            hook_entry=stats.hook_entry,
            best_rev=best_rev,
            count=len(stats.repos),
            source_files=stats.source_files,
            all_entries=stats.all_entries,
        )
    )


def _repo_proposal(
    config_dir: Path, repo_url: str, hooks: list[HookProposal], revs: list[str]
) -> RepoProposal:
    """Build one repo proposal from grouped hook proposals."""
    best_rev = _pick_best_rev(revs) if revs else ""
    hooks.sort(key=lambda h: h.hook_id)
    return RepoProposal(
        repo_url=repo_url,
        best_rev=best_rev,
        hooks=hooks,
        target_path=config_dir / f"999_detected_{extract_repo_slug(repo_url)}.yaml",
    )


def find_hook_proposals(
    repo_contents: dict[str, list[tuple[str, Path]]],
    config_dir: Path,
    *,
    min_count: int = 3,
) -> list[RepoProposal]:
    """Find individual hooks appearing in >= min_count repos.

    repo_contents maps repo_name -> list of (YAML_content, source_file_path).
    Each YAML content is a list of repo entries (from hook files or .pre-commit-config.yaml).
    """
    yaml = YAML()

    seen: dict[tuple[str, str], _HookStats] = {}

    for repo_name, content_pairs in repo_contents.items():
        repo_keys_seen: set[tuple[str, str]] = set()
        for content, source_file in content_pairs:
            _scan_content_pair(
                yaml, seen, repo_keys_seen, repo_name, content, source_file
            )

    repo_groups: dict[str, list[HookProposal]] = defaultdict(list)
    rev_by_repo: dict[str, list[str]] = defaultdict(list)
    for (repo_url, hook_id), stats in seen.items():
        _append_qualifying_proposal(
            repo_groups, rev_by_repo, repo_url, hook_id, stats, min_count
        )

    results = [
        _repo_proposal(config_dir, repo_url, hook_proposals, rev_by_repo[repo_url])
        for repo_url, hook_proposals in repo_groups.items()
    ]

    results.sort(key=lambda r: sum(h.count for h in r.hooks), reverse=True)
    return results


def load_existing_hook_ids(target_path: Path) -> set[str]:
    """Read an existing proposal file and return set of hook_ids already present."""
    if not target_path.is_file():
        return set()

    yaml = YAML()
    data = yaml.load(target_path.read_text())
    if data is None:
        return set()

    ids: set[str] = set()
    for entry in repo_entries_from_loaded(data):
        for hook in hook_entries_from_repo(entry):
            if "id" in hook:
                ids.add(str(hook["id"]))
    return ids


def _load_entries_and_hook_ids(
    target_path: Path, yaml: YAML
) -> tuple[list[dict[str, Any]], set[str]]:
    """Load existing repo entries and hook ids from a proposal file."""
    if not target_path.is_file():
        return [], set()

    data = yaml.load(target_path.read_text())
    entries = repo_entries_from_loaded(data)
    existing_ids = {
        str(hook["id"])
        for entry in entries
        for hook in hook_entries_from_repo(entry)
        if "id" in hook
    }
    return entries, existing_ids


def _find_repo_entry(
    entries: list[dict[str, Any]], repo_url: str
) -> dict[str, Any] | None:
    """Return the first entry matching a repo URL."""
    for entry in entries:
        if str(entry.get("repo", "")) == repo_url:
            return entry
    return None


def _merge_hooks_into_entry(
    entry: dict[str, Any], repo_url: str, rev: str, hooks_to_add: list[dict[str, Any]]
) -> None:
    """Append hooks to an existing repo entry and normalize rev."""
    entry["hooks"] = list(entry.get("hooks", [])) + hooks_to_add
    if repo_url in {"local", "meta"}:
        entry.pop("rev", None)
    elif rev:
        entry["rev"] = rev


def _new_repo_entry(
    repo_url: str, rev: str, hooks_to_add: list[dict[str, Any]]
) -> dict[str, Any]:
    """Build a new repo entry for proposal output."""
    entry: dict[str, Any] = {"repo": repo_url, "hooks": hooks_to_add}
    if repo_url not in {"local", "meta"} and rev:
        entry["rev"] = rev
    return entry


def merge_hooks_into_file(
    target_path: Path, repo_url: str, rev: str, new_hooks: list[dict[str, Any]]
) -> None:
    """Create or append hooks to a proposal file, skipping duplicates by hook_id."""
    yaml = YAML()
    yaml.default_flow_style = False

    entries, existing_ids = _load_entries_and_hook_ids(target_path, yaml)
    hooks_to_add = [h for h in new_hooks if str(h.get("id", "")) not in existing_ids]
    if not hooks_to_add:
        return

    target_entry = _find_repo_entry(entries, repo_url)
    if target_entry is not None:
        _merge_hooks_into_entry(target_entry, repo_url, rev, hooks_to_add)
    else:
        entries.append(_new_repo_entry(repo_url, rev, hooks_to_add))

    buf = io.StringIO()
    yaml.dump(entries, buf)
    target_path.write_text(buf.getvalue())


def _filter_hooks(hooks: object, hook_id: str) -> tuple[list[dict[str, Any]], bool]:
    """Return hooks without hook_id and whether any hook was removed."""
    if not isinstance(hooks, list):
        return [], False

    filtered_hooks = [
        h
        for h in hooks
        if not (isinstance(h, dict) and str(h.get("id", "")) == hook_id)
    ]
    return filtered_hooks, len(filtered_hooks) != len(hooks)


def _entries_without_hook(
    entries: list[dict[str, Any]], repo_url: str, hook_id: str
) -> tuple[list[dict[str, Any]], bool]:
    """Return entries with one hook removed and whether anything changed."""
    modified = False
    entries_to_keep: list[dict[str, Any]] = []
    for entry in entries:
        if str(entry.get("repo", "")) != repo_url:
            entries_to_keep.append(entry)
            continue

        filtered_hooks, entry_modified = _filter_hooks(entry.get("hooks", []), hook_id)
        modified = entry_modified or modified
        if filtered_hooks:
            entry["hooks"] = filtered_hooks
            entries_to_keep.append(entry)
    return entries_to_keep, modified


def delete_hook_from_file(file_path: Path, repo_url: str, hook_id: str) -> bool:
    """Remove a specific hook from a YAML file.

    Removes the repo entry if no hooks remain. Deletes the file if empty.
    Returns True if the file was modified.
    """
    if not file_path.is_file():
        return False

    yaml = YAML()
    content = file_path.read_text()
    data = yaml.load(content)
    if data is None:
        return False

    entries_obj = repo_entries_object(data)
    if not isinstance(entries_obj, list):
        return False

    entries = [entry for entry in entries_obj if isinstance(entry, dict)]
    entries_to_keep, modified = _entries_without_hook(entries, repo_url, hook_id)

    if not modified:
        return False

    if not entries_to_keep:
        file_path.unlink()
        return True

    if is_repos_mapping(data):
        data["repos"] = entries_to_keep
        out = data
    else:
        out = entries_to_keep

    buf = io.StringIO()
    yaml.dump(out, buf)
    file_path.write_text(buf.getvalue())
    return True


def _matching_hook(
    entries: list[dict[str, Any]], repo_url: str, hook_id: str
) -> dict[str, Any] | None:
    """Return a hook entry by repo URL and hook id."""
    for entry in entries:
        if str(entry.get("repo", "")) != repo_url:
            continue
        for hook in hook_entries_from_repo(entry):
            if str(hook.get("id", "")) == hook_id:
                return hook
    return None


def delete_hook_if_matches(
    file_path: Path, repo_url: str, hook_id: str, reference: Mapping[str, Any]
) -> bool:
    """Delete hook from file only if it perfectly matches reference.

    Reads the file, finds the hook by (repo_url, hook_id), checks is_perfect_match().
    If match, delegates to delete_hook_from_file(). Returns True if deleted.
    """
    if not file_path.is_file():
        return False

    yaml = YAML()
    data = yaml.load(file_path.read_text())
    if data is None:
        return False

    hook = _matching_hook(repo_entries_from_loaded(data), repo_url, hook_id)
    if hook is None:
        return False
    if not is_perfect_match(dict(hook), reference):
        return False
    return delete_hook_from_file(file_path, repo_url, hook_id)
