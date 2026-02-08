"""Detect common hooks across repos and propose promoting them to central config."""

import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

from ruamel.yaml import YAML


@dataclass
class Proposal:
    """A hook entry proposed for promotion to central config."""

    repo_url: str
    hook_id: str  # first hook id, used for filename
    best_rev: str
    count: int
    content: str  # ready-to-write YAML
    target_path: Path
    already_exists: bool


def normalize_repo_entry(entry: dict) -> dict:
    """Normalize a repo entry for comparison: remove rev, sort keys."""
    normalized = {k: v for k, v in entry.items() if k != "rev"}
    return json.loads(json.dumps(normalized, sort_keys=True))


def _pick_best_rev(revs: list[str]) -> str:
    """Pick the highest version from a list of rev strings."""

    def _version_key(rev: str) -> list[int]:
        digits = re.findall(r"\d+", rev)
        return [int(d) for d in digits]

    return max(revs, key=_version_key)


def _make_hook_id_for_filename(entry: dict) -> str:
    """Extract a clean hook-id string for use in a filename."""
    hooks = entry.get("hooks", [])
    if hooks and isinstance(hooks, list) and isinstance(hooks[0], dict):
        return str(hooks[0].get("id", "unknown"))
    # Fallback: use repo URL last segment
    repo_url = str(entry.get("repo", "unknown"))
    return repo_url.rstrip("/").rsplit("/", 1)[-1]


def find_proposals(
    repo_contents: dict[str, list[str]],
    config_dir: Path,
    *,
    min_count: int = 3,
) -> list[Proposal]:
    """Find repo entries appearing in >= min_count repos.

    repo_contents maps repo_name -> list of YAML content strings (each is a
    list of repo entries, from hook files or .pre-commit-config.yaml).
    """
    yaml = YAML()

    # normalized_key -> {revs: list[str], entry: dict, repos: set[str]}
    seen: dict[str, dict] = {}

    for repo_name, contents in repo_contents.items():
        # Deduplicate within a single repo (same entry shouldn't count twice)
        repo_keys_seen: set[str] = set()

        for content in contents:
            loaded = yaml.load(content)
            if loaded is None:
                continue
            entries: list[dict] = []
            if isinstance(loaded, list):
                entries = loaded
            elif isinstance(loaded, dict) and "repos" in loaded:
                entries = loaded["repos"]

            for entry in entries:
                if not isinstance(entry, dict) or "repo" not in entry:
                    continue
                normalized = normalize_repo_entry(entry)
                key = json.dumps(normalized, sort_keys=True)

                if key in repo_keys_seen:
                    continue
                repo_keys_seen.add(key)

                if key not in seen:
                    seen[key] = {"entry": entry, "revs": [], "repos": set()}
                seen[key]["repos"].add(repo_name)
                rev = str(entry.get("rev", ""))
                if rev:
                    seen[key]["revs"].append(rev)

    proposals: list[Proposal] = []
    for key, data in seen.items():
        if len(data["repos"]) < min_count:
            continue

        entry = data["entry"]
        best_rev = _pick_best_rev(data["revs"]) if data["revs"] else ""
        hook_id = _make_hook_id_for_filename(entry)
        target_name = f"999_detected_{hook_id}.yaml"
        target_path = config_dir / target_name
        already_exists = target_path.exists()

        # Build content with best rev
        out_entry = dict(entry)
        if best_rev:
            out_entry["rev"] = best_rev

        buf = io.StringIO()
        yaml_out = YAML()
        yaml_out.default_flow_style = False
        yaml_out.dump([out_entry], buf)

        proposals.append(
            Proposal(
                repo_url=str(entry.get("repo", "")),
                hook_id=hook_id,
                best_rev=best_rev,
                count=len(data["repos"]),
                content=buf.getvalue(),
                target_path=target_path,
                already_exists=already_exists,
            )
        )

    proposals.sort(key=lambda p: p.hook_id)
    return proposals
