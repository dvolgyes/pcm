"""CLI commands for PCM — Pre-Commit Manager."""

import sys
from pathlib import Path

import click
from loguru import logger

from pcm.checker import check_pre_commit_installed
from pcm.discovery import find_git_repos
from pcm.propose_command import run_propose
from pcm.render_command import run_render
from pcm.simplify_command import run_simplify
from pcm.updater import fetch_latest_tag
from pcm.update_command import run_update


def _setup_logging(logfile: str | None, loglevel: str) -> None:
    """Configure loguru: remove defaults, add stderr + optional file."""
    logger.remove()
    logger.add(sys.stderr, level=loglevel.upper())
    if logfile:
        logger.add(logfile, level=loglevel.upper())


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
    run_render(config_dir, root, scan_all, existing_only, dry_run, recursive)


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
    run_update(
        config_dir,
        root,
        update_all,
        update_global,
        update_project,
        update_local,
        dry_run,
        recursive,
        fetch_latest_tag,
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
    run_simplify(config_dir, root, dry_run, recursive)


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    required=True,
    help="Central hooks directory (where proposals are written).",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "-r",
    "--recursive",
    is_flag=True,
    default=False,
    help="Include nested repos.",
)
@click.option(
    "--accept-all",
    is_flag=True,
    default=False,
    help="Accept all proposals without prompting.",
)
@click.option(
    "--min-count",
    type=int,
    default=3,
    help="Minimum occurrences to trigger a proposal.",
)
@click.option(
    "--merge-variants/--no-merge-variants",
    default=True,
    help="Merge differing hook variants (default: merge).",
)
def propose(
    config_dir: str,
    root: str,
    recursive: bool,
    accept_all: bool,
    min_count: int,
    merge_variants: bool,
) -> None:
    """Propose promoting common hooks to central config."""
    run_propose(config_dir, root, recursive, accept_all, min_count, merge_variants)
