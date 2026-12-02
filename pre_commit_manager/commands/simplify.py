"""The simplify command."""

import click

from pre_commit_manager.commands import options
from pre_commit_manager.simplify_command import run_simplify


@click.command()
@options.config
@options.root
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show what would be removed."
)
@options.recursive
def simplify(
    *, config_dir: str | None, root: str, dry_run: bool, recursive: bool
) -> None:
    """Remove hook files that duplicate a more generic source level."""
    run_simplify(config_dir=config_dir, root=root, dry_run=dry_run, recursive=recursive)
