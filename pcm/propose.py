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

    # (repo_url, hook_id) -> {hook_entry, revs, repos, source_files}
    seen: dict[tuple[str, str], dict[str, Any]] = {}

    for repo_name, content_pairs in repo_contents.items():
        # Deduplicate within a single repo
        repo_keys_seen: set[tuple[str, str]] = set()

        for content, source_file in content_pairs:
            loaded = yaml.load(content)
            if loaded is None:
                continue

            entries: list[dict[str, Any]] = []
            if isinstance(loaded, list):
                entries = loaded
            elif isinstance(loaded, dict) and "repos" in loaded:
                entries = loaded["repos"]

            for entry in entries:
                if not isinstance(entry, dict) or "repo" not in entry:
                    continue
                repo_url = str(entry["repo"])
                rev = str(entry.get("rev", ""))
                hooks = entry.get("hooks", [])
                if not isinstance(hooks, list):
                    continue

                for hook in hooks:
                    if not isinstance(hook, dict) or "id" not in hook:
                        continue
                    hook_id = str(hook["id"])
                    key = (repo_url, hook_id)

                    if key in repo_keys_seen:
                        continue
                    repo_keys_seen.add(key)

                    if key not in seen:
                        seen[key] = {
                            "hook_entry": dict(hook),
                            "all_entries": [],
                            "revs": [],
                            "repos": set(),
                            "source_files": [],
                        }
                    seen[key]["all_entries"].append(dict(hook))
                    seen[key]["repos"].add(repo_name)
                    if rev:
                        seen[key]["revs"].append(rev)
                    seen[key]["source_files"].append(source_file)

    # Filter by min_count, group by repo_url
    repo_groups: dict[str, list[HookProposal]] = defaultdict(list)
    rev_by_repo: dict[str, list[str]] = defaultdict(list)

    for (repo_url, hook_id), data in seen.items():
        if len(data["repos"]) < min_count:
            continue
        best_rev = _pick_best_rev(data["revs"]) if data["revs"] else ""
        rev_by_repo[repo_url].extend(data["revs"])

        proposal = HookProposal(
            repo_url=repo_url,
            hook_id=hook_id,
            hook_entry=data["hook_entry"],
            best_rev=best_rev,
            count=len(data["repos"]),
            source_files=data["source_files"],
            all_entries=data["all_entries"],
        )
        repo_groups[repo_url].append(proposal)

    # Build RepoProposals
    results: list[RepoProposal] = []
    for repo_url, hook_proposals in repo_groups.items():
        best_rev = (
            _pick_best_rev(rev_by_repo[repo_url]) if rev_by_repo[repo_url] else ""
        )
        slug = extract_repo_slug(repo_url)
        target_path = config_dir / f"999_detected_{slug}.yaml"

        hook_proposals.sort(key=lambda h: h.hook_id)
        results.append(
            RepoProposal(
                repo_url=repo_url,
                best_rev=best_rev,
                hooks=hook_proposals,
                target_path=target_path,
            )
        )

    # Sort repos by total hits (sum of hook counts) descending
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

    entries: list[dict[str, Any]] = []
    if isinstance(data, list):
        entries = data
    elif isinstance(data, dict) and "repos" in data:
        entries = data["repos"]

    ids: set[str] = set()
    for entry in entries:
        for hook in entry.get("hooks", []):
            if isinstance(hook, dict) and "id" in hook:
                ids.add(str(hook["id"]))
    return ids


def merge_hooks_into_file(
    target_path: Path, repo_url: str, rev: str, new_hooks: list[dict[str, Any]]
) -> None:
    """Create or append hooks to a proposal file, skipping duplicates by hook_id."""
    yaml = YAML()
    yaml.default_flow_style = False

    existing_ids: set[str] = set()
    entries: list[dict[str, Any]] = []

    if target_path.is_file():
        data = yaml.load(target_path.read_text())
        if isinstance(data, list):
            entries = [e for e in data if isinstance(e, dict)]
        elif isinstance(data, dict) and "repos" in data:
            entries = list(data["repos"])

        for entry in entries:
            for hook in entry.get("hooks", []):
                if isinstance(hook, dict) and "id" in hook:
                    existing_ids.add(str(hook["id"]))

    # Filter out hooks already present
    hooks_to_add = [h for h in new_hooks if str(h.get("id", "")) not in existing_ids]
    if not hooks_to_add:
        return

    # Find existing entry for this repo_url or create new one
    target_entry = None
    for entry in entries:
        if isinstance(entry, dict) and str(entry.get("repo", "")) == repo_url:
            target_entry = entry
            break

    is_local_or_meta = repo_url in {"local", "meta"}

    if target_entry is not None:
        existing_hooks = target_entry.get("hooks", [])
        target_entry["hooks"] = list(existing_hooks) + hooks_to_add
        if is_local_or_meta:
            target_entry.pop("rev", None)
        elif rev:
            target_entry["rev"] = rev
    else:
        new_entry: dict[str, Any] = {"repo": repo_url, "hooks": hooks_to_add}
        if not is_local_or_meta and rev:
            new_entry["rev"] = rev
        entries.append(new_entry)

    buf = io.StringIO()
    yaml.dump(entries, buf)
    target_path.write_text(buf.getvalue())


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

    # Determine structure: list of entries or dict with "repos" key
    is_repos_dict = isinstance(data, dict) and "repos" in data
    entries: list[dict[str, Any]] = []
    if isinstance(data, list):
        entries = data
    elif is_repos_dict:
        entries = data["repos"]
    else:
        return False

    modified = False
    entries_to_keep: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict) or str(entry.get("repo", "")) != repo_url:
            entries_to_keep.append(entry)
            continue
        hooks = entry.get("hooks", [])
        filtered_hooks = [
            h
            for h in hooks
            if not (isinstance(h, dict) and str(h.get("id", "")) == hook_id)
        ]
        if len(filtered_hooks) != len(hooks):
            modified = True
        if filtered_hooks:
            entry["hooks"] = filtered_hooks
            entries_to_keep.append(entry)

    if not modified:
        return False

    if not entries_to_keep:
        file_path.unlink()
        return True

    if is_repos_dict:
        data["repos"] = entries_to_keep
        out = data
    else:
        out = entries_to_keep

    buf = io.StringIO()
    yaml.dump(out, buf)
    file_path.write_text(buf.getvalue())
    return True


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

    entries: list[dict[str, Any]] = []
    if isinstance(data, list):
        entries = data
    elif isinstance(data, dict) and "repos" in data:
        entries = data["repos"]
    else:
        return False

    for entry in entries:
        if not isinstance(entry, dict) or str(entry.get("repo", "")) != repo_url:
            continue
        for hook in entry.get("hooks", []):
            if not isinstance(hook, dict) or str(hook.get("id", "")) != hook_id:
                continue
            if is_perfect_match(dict(hook), reference):
                return delete_hook_from_file(file_path, repo_url, hook_id)

    return False
