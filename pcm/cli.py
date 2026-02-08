"""CLI commands for PCM — Pre-Commit Manager."""

import sys
from pathlib import Path

import click
from loguru import logger
from ruamel.yaml import YAML

from pcm.checker import check_pre_commit_installed
from pcm.discovery import find_git_repos
from pcm.hooks import collect_hooks, validate_hooks
from pcm.models import HookFile, SourceLevel
from pcm.renderer import render_hooks, write_config
from pcm.resolver import resolve_hooks
from pcm.simplify import find_redundant_hooks
from pcm.updater import fetch_latest_tag, update_rev_in_file


def _setup_logging(logfile: str | None, loglevel: str) -> None:
    """Configure loguru: remove defaults, add stderr + optional file."""
    logger.remove()
    logger.add(sys.stderr, level=loglevel.upper())
    if logfile:
        logger.add(logfile, level=loglevel.upper())


def _ensure_local_in_gitignore(repo: Path) -> None:
    """Auto-add .pre-commit-local-config.d/ to .gitignore if missing."""
    gitignore = repo / ".gitignore"
    entry = ".pre-commit-local-config.d/"
    if gitignore.is_file():
        content = gitignore.read_text()
        if entry in content:
            return
        if not content.endswith("\n"):
            content += "\n"
        content += entry + "\n"
        gitignore.write_text(content)
    else:
        gitignore.write_text(entry + "\n")
    logger.info(f"Added {entry} to {gitignore}")


def _collect_all_hooks(repo: Path, config_dir: Path | None) -> list[HookFile]:
    """Collect hooks from all three levels for a repo."""
    all_hooks: list[HookFile] = []

    if config_dir:
        all_hooks.extend(collect_hooks(config_dir, SourceLevel.CENTRAL))
    all_hooks.extend(collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT))
    all_hooks.extend(
        collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
    )
    return all_hooks


@click.group()
@click.option("--logfile", default=None, help="Optional log file output.")
@click.option(
    "--loglevel", default="INFO", help="Log level (DEBUG, INFO, WARNING, ERROR)."
)
def cli(logfile: str | None, loglevel: str) -> None:
    """PCM — Pre-Commit Manager."""
    _setup_logging(logfile, loglevel)


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "--all", "scan_all", is_flag=True, default=False, help="Apply to all git repos."
)
@click.option(
    "--existing-only",
    is_flag=True,
    default=False,
    help="Only repos with .pre-commit-config.d/.",
)
@click.option("--dry-run", is_flag=True, default=False, help="Print without writing.")
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def render(
    config_dir: str | None,
    root: str,
    scan_all: bool,
    existing_only: bool,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Render .pre-commit-config.yaml for discovered repos."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    if not scan_all and not existing_only:
        existing_only = click.confirm(
            "No --all or --existing-only given. Use --existing-only?", default=True
        )
        if not existing_only:
            scan_all = True

    repos = find_git_repos(root_path, existing_only=existing_only, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        logger.info(f"Processing: {repo}")
        all_hooks = _collect_all_hooks(repo, config_path)

        if not all_hooks:
            logger.info(f"  Skipped (no hook files): {repo}")
            continue

        try:
            validate_hooks(all_hooks)
        except ValueError as e:
            logger.error(f"  Validation error in {repo}: {e}")
            continue

        resolved = resolve_hooks(all_hooks)
        for rh in resolved:
            status = "disabled" if rh.disabled else f"active ({rh.source.value})"
            also = f" [also in: {', '.join(rh.also_in)}]" if rh.also_in else ""
            logger.info(f"  {rh.name}: {status}{also}")

        output = render_hooks(resolved)

        if dry_run:
            click.echo(f"--- {repo / '.pre-commit-config.yaml'} ---")
            click.echo(output)
        else:
            write_config(repo / ".pre-commit-config.yaml", output)
            _ensure_local_in_gitignore(repo)
            logger.info(f"  Wrote: {repo / '.pre-commit-config.yaml'}")


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan.",
)
@click.option(
    "--all", "update_all", is_flag=True, default=False, help="Update all source levels."
)
@click.option(
    "--global",
    "update_global",
    is_flag=True,
    default=False,
    help="Update central hooks.",
)
@click.option(
    "--project",
    "update_project",
    is_flag=True,
    default=False,
    help="Update project hooks.",
)
@click.option(
    "--local", "update_local", is_flag=True, default=False, help="Update local hooks."
)
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show updates without writing."
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def update(
    config_dir: str | None,
    root: str,
    update_all: bool,
    update_global: bool,
    update_project: bool,
    update_local: bool,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Update rev: fields to latest tags in hook files."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    # Default to --all if nothing specified
    if not any([update_all, update_global, update_project, update_local]):
        update_all = True

    levels_to_update: set[SourceLevel] = set()
    if update_all or update_global:
        levels_to_update.add(SourceLevel.CENTRAL)
    if update_all or update_project:
        levels_to_update.add(SourceLevel.PROJECT)
    if update_all or update_local:
        levels_to_update.add(SourceLevel.LOCAL)

    repos = find_git_repos(root_path, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        all_hooks = _collect_all_hooks(repo, config_path)
        yaml_hooks = [
            h for h in all_hooks if not h.is_disable and h.source in levels_to_update
        ]

        for hook in yaml_hooks:
            yaml = YAML()
            data = yaml.load(hook.content)
            if not isinstance(data, list):
                continue

            for entry in data:
                if not isinstance(entry, dict) or "repo" not in entry:
                    continue
                repo_url = str(entry["repo"])
                latest = fetch_latest_tag(repo_url)
                if latest is None:
                    logger.debug(f"  No tag found for {repo_url}")
                    continue
                current_rev = str(entry.get("rev", ""))
                if current_rev == latest:
                    logger.debug(f"  {hook.path.name} already at {latest}")
                    continue
                if dry_run:
                    logger.info(
                        f"  Would update {hook.path.name}: {current_rev} -> {latest}"
                    )
                elif update_rev_in_file(hook.path, latest):
                    logger.info(
                        f"  Updated {hook.path.name}: {current_rev} -> {latest}"
                    )


@cli.command("check-install")
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan.",
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def check_install(
    root: str,
    recursive: bool,
) -> None:
    """Check which repos have pre-commit installed."""
    root_path = Path(root)
    repos = find_git_repos(root_path, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        installed = check_pre_commit_installed(repo)
        status = "installed" if installed else "MISSING"
        logger.info(f"{repo}: pre-commit hook {status}")


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show what would be removed."
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def simplify(
    config_dir: str | None,
    root: str,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Remove hook files that duplicate a more generic source level."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    repos = find_git_repos(root_path, existing_only=True, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        logger.info(f"Processing: {repo}")
        all_hooks = _collect_all_hooks(repo, config_path)

        if not all_hooks:
            logger.info(f"  Skipped (no hook files): {repo}")
            continue

        redundant = find_redundant_hooks(all_hooks)
        if not redundant:
            logger.info(f"  No redundant hooks in {repo}")
            continue

        for h in redundant:
            if dry_run:
                logger.info(
                    f"  Would remove: {h.path} (duplicate of {h.name} at a more generic level)"
                )
            else:
                h.path.unlink()
                logger.info(f"  Removed: {h.path}")
