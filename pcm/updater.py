"""Fetch latest tags and update rev fields in hook YAML files."""

import io
import re
from pathlib import Path

import httpx
from loguru import logger
from ruamel.yaml import YAML

_GITHUB_RE = re.compile(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?$")


def _fetch_github_latest_tag(owner: str, repo: str) -> str | None:
    """Fetch the latest tag from GitHub, trying releases first, then tags."""
    # Try releases/latest first (fast, single object)
    release_url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    try:
        resp = httpx.get(release_url, timeout=10, follow_redirects=True)
        if resp.status_code == 200:
            tag = resp.json().get("tag_name")
            if tag:
                return tag
    except httpx.HTTPError:
        pass

    # Fallback: list tags (works for repos without releases, e.g. mirrors-mypy)
    tags_url = f"https://api.github.com/repos/{owner}/{repo}/tags?per_page=1"
    try:
        resp = httpx.get(tags_url, timeout=10, follow_redirects=True)
        if resp.status_code == 200:
            tags = resp.json()
            if tags:
                return tags[0]["name"]
    except httpx.HTTPError as e:
        logger.warning(f"Failed to fetch latest tag for {owner}/{repo}: {e}")
    return None


def fetch_latest_tag(repo_url: str) -> str | None:
    """Fetch latest tag for a repo URL. Currently supports GitHub only."""
    if repo_url == "local":
        return None
    m = _GITHUB_RE.match(repo_url)
    if not m:
        return None
    return _fetch_github_latest_tag(m.group(1), m.group(2))


def update_rev_in_file(hook_file: Path | str, new_rev: str) -> bool:
    """Update the rev field in a hook YAML file. Returns True if changed."""
    hook_file = Path(hook_file)
    if hook_file.suffix == ".DISABLE":
        return False

    yaml = YAML()
    yaml.preserve_quotes = True
    content = hook_file.read_text()
    data = yaml.load(content)

    if not isinstance(data, list):
        return False

    changed = False
    for entry in data:
        if isinstance(entry, dict) and "rev" in entry:
            old_rev = str(entry["rev"])
            if old_rev != new_rev:
                entry["rev"] = new_rev
                changed = True

    if changed:
        buf = io.StringIO()
        yaml.dump(data, buf)
        hook_file.write_text(buf.getvalue())

    return changed
