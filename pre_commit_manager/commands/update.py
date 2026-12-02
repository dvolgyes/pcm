"""The update command."""

import click

from pre_commit_manager.commands import options
from pre_commit_manager.release_tags import fetch_latest_tag
from pre_commit_manager.update_command import run_update


@click.command()
@options.config
@options.root
@click.option(
    "--all", "levels", flag_value="all", multiple=True, help="Update all source levels."
)
@click.option(
    "--global",
    "levels",
    flag_value="central",
    multiple=True,
    help="Update central hooks.",
)
@click.option(
    "--project",
    "levels",
    flag_value="project",
    multiple=True,
    help="Update project hooks.",
)
@click.option(
    "--local", "levels", flag_value="local", multiple=True, help="Update local hooks."
)
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show updates without writing."
)
@options.recursive
def update(
    *,
    config_dir: str | None,
    root: str,
    levels: tuple[str, ...],
    dry_run: bool,
    recursive: bool,
) -> None:
    """Update rev: fields to latest tags in hook files."""
    run_update(
        config_dir=config_dir,
        root=root,
        levels=levels,
        dry_run=dry_run,
        recursive=recursive,
        fetch_latest_tag=fetch_latest_tag,
    )
