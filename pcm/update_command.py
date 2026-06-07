"""Implementation for the update CLI command."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from loguru import logger
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from pcm.discovery import find_git_repos
from pcm.hooks import collect_hooks
from pcm.models import HookFile, SourceLevel
from pcm.updater import update_rev_in_file
from pcm.yaml_entries import repo_entries_from_loaded


FetchLatestTag = Callable[[str], str | None]


def run_update(
    config_dir: str | None,
    root: str,
    update_all: bool,
    update_global: bool,
    update_project: bool,
    update_local: bool,
    dry_run: bool,
    recursive: bool,
    fetch_latest_tag: FetchLatestTag,
) -> None:
    """Update rev fields to latest tags in selected hook levels."""
    config_path = Path(config_dir) if config_dir else None
    levels_to_update = _selected_levels(
        update_all, update_global, update_project, update_local
    )
    repos = find_git_repos(Path(root), recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    tag_cache: dict[str, str | None] = {}
    _update_central_hooks(
        config_path, levels_to_update, dry_run, fetch_latest_tag, tag_cache
    )
    _update_repo_hooks(repos, levels_to_update, dry_run, fetch_latest_tag, tag_cache)


def _selected_levels(
    update_all: bool, update_global: bool, update_project: bool, update_local: bool
) -> set[SourceLevel]:
    """Return source levels selected by update flags."""
    if not any([update_all, update_global, update_project, update_local]):
        update_all = True

    levels: set[SourceLevel] = set()
    if update_all or update_global:
        levels.add(SourceLevel.CENTRAL)
    if update_all or update_project:
        levels.add(SourceLevel.PROJECT)
    if update_all or update_local:
        levels.add(SourceLevel.LOCAL)
    return levels


def _cached_latest_tag(
    repo_url: str, fetch_latest_tag: FetchLatestTag, tag_cache: dict[str, str | None]
) -> str | None:
    """Fetch a latest tag once per repo URL."""
    if repo_url not in tag_cache:
        tag_cache[repo_url] = fetch_latest_tag(repo_url)
    return tag_cache[repo_url]


def _update_central_hooks(
    config_path: Path | None,
    levels_to_update: set[SourceLevel],
    dry_run: bool,
    fetch_latest_tag: FetchLatestTag,
    tag_cache: dict[str, str | None],
) -> None:
    """Update central hooks once when selected."""
    if SourceLevel.CENTRAL not in levels_to_update or config_path is None:
        return

    logger.info(f"Updating central hooks: {config_path}")
    hooks = collect_hooks(config_path, SourceLevel.CENTRAL)
    _process_hooks(_yaml_hooks(hooks), dry_run, fetch_latest_tag, tag_cache)


def _update_repo_hooks(
    repos: list[Path],
    levels_to_update: set[SourceLevel],
    dry_run: bool,
    fetch_latest_tag: FetchLatestTag,
    tag_cache: dict[str, str | None],
) -> None:
    """Update selected project and local hooks for each repository."""
    per_repo_levels = levels_to_update - {SourceLevel.CENTRAL}
    for repo in repos:
        logger.info(f"Processing: {repo}")
        hooks = _repo_hooks(repo, per_repo_levels)
        if not hooks:
            logger.info(f"  No hook files to update in {repo}")
            continue
        _process_hooks(hooks, dry_run, fetch_latest_tag, tag_cache)


def _repo_hooks(repo: Path, levels: set[SourceLevel]) -> list[HookFile]:
    """Collect selected YAML hooks from one repository."""
    hooks: list[HookFile] = []
    if SourceLevel.PROJECT in levels:
        hooks.extend(collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT))
    if SourceLevel.LOCAL in levels:
        hooks.extend(
            collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
        )
    return _yaml_hooks(hooks)


def _yaml_hooks(hooks: list[HookFile]) -> list[HookFile]:
    """Return non-disable hook files."""
    return [hook for hook in hooks if not hook.is_disable]


def _process_hooks(
    hooks: list[HookFile],
    dry_run: bool,
    fetch_latest_tag: FetchLatestTag,
    tag_cache: dict[str, str | None],
) -> None:
    """Process rev updates for hook files."""
    for hook in hooks:
        for entry in _load_update_entries(hook):
            _process_entry(hook, entry, dry_run, fetch_latest_tag, tag_cache)


def _load_update_entries(hook: HookFile) -> list[dict[str, Any]]:
    """Load repo entries from one hook file, logging malformed YAML."""
    yaml = YAML()
    try:
        data = yaml.load(hook.content)
    except YAMLError as e:
        logger.warning(f"Skipping malformed file {hook.path}: {e}")
        return []
    if not isinstance(data, list):
        return []
    return repo_entries_from_loaded(data)


def _process_entry(
    hook: HookFile,
    entry: dict[str, Any],
    dry_run: bool,
    fetch_latest_tag: FetchLatestTag,
    tag_cache: dict[str, str | None],
) -> None:
    """Update one parsed repo entry when a newer tag exists."""
    repo_url = str(entry.get("repo", ""))
    if repo_url == "local":
        logger.debug(f"  Skipping local hook in {hook.path.name}")
        return

    current_rev = str(entry.get("rev", ""))
    logger.info(f"  Checking {hook.path.name}: {repo_url} ({current_rev})")
    latest = _cached_latest_tag(repo_url, fetch_latest_tag, tag_cache)
    _apply_latest_tag(hook, repo_url, current_rev, latest, dry_run)


def _apply_latest_tag(
    hook: HookFile, repo_url: str, current_rev: str, latest: str | None, dry_run: bool
) -> None:
    """Log or apply a latest-tag update for one hook file."""
    if latest is None:
        logger.warning(f"  No tag found for {repo_url}")
        return
    if current_rev == latest:
        logger.info(f"  Already at latest: {latest}")
        return
    if dry_run:
        logger.info(f"  Would update {hook.path.name}: {current_rev} -> {latest}")
        return
    if update_rev_in_file(hook.path, latest):
        logger.info(f"  Updated {hook.path.name}: {current_rev} -> {latest}")
