"""Fetch latest tags and update rev fields in hook YAML files."""

import io
from pathlib import Path

import git as gitpython
from loguru import logger
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from pcm.hooks import sanitize_yaml_text
from pcm.yaml_entries import repo_entries_from_loaded


def _update_entry_rev(entry: object, new_rev: str) -> bool:
    """Update one repo entry rev and return whether it changed."""
    if not isinstance(entry, dict):
        return False

    if entry.get("repo") in {"local", "meta"} and "rev" in entry:
        del entry["rev"]
        return True

    if "rev" not in entry:
        return False

    old_rev = str(entry["rev"])
    if old_rev == new_rev:
        return False

    entry["rev"] = new_rev
    return True


def _fetch_latest_tag_git(repo_url: str) -> str | None:
    """Fetch latest tag via git ls-remote (no rate limits, no auth)."""
    g = gitpython.cmd.Git()
    try:
        output = str(g.ls_remote("--tags", "--sort=-v:refname", repo_url))
    except gitpython.GitCommandError as e:
        logger.warning(f"Failed to fetch tags for {repo_url}: {e}")
        return None
    if not output:
        return None
    # First line = latest tag: "<hash>\trefs/tags/<name>"
    first_line = output.split("\n", 1)[0]
    ref = first_line.split("\t", 1)[1]  # "refs/tags/v1.2.3"
    tag = ref.removeprefix("refs/tags/")
    # Skip dereferenced annotated tag entries (^{})
    if tag.endswith("^{}"):
        tag = tag.removesuffix("^{}")
    return tag


def fetch_latest_tag(repo_url: str) -> str | None:
    """Fetch latest tag for a repo URL via git ls-remote."""
    if repo_url == "local":
        return None
    return _fetch_latest_tag_git(repo_url)


def update_rev_in_file(hook_file: Path | str, new_rev: str) -> bool:
    """Update the rev field in a hook YAML file. Returns True if changed."""
    hook_file = Path(hook_file)
    if hook_file.suffix == ".DISABLE":
        return False

    yaml = YAML()
    yaml.preserve_quotes = True
    content = sanitize_yaml_text(hook_file.read_text())
    try:
        data = yaml.load(content)
    except YAMLError as e:
        logger.warning(f"Skipping malformed file {hook_file}: {e}")
        return False

    changed = False
    for entry in repo_entries_from_loaded(data):
        changed = _update_entry_rev(entry, new_rev) or changed

    if changed:
        buf = io.StringIO()
        yaml.dump(data, buf)
        hook_file.write_text(buf.getvalue())

    return changed
