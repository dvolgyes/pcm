"""The render command."""

import click

from pre_commit_manager.commands import options
from pre_commit_manager.render_command import run_render


@click.command()
@options.config
@options.root
@click.option(
    "--all", "scan", flag_value="all", multiple=True, help="Apply to all git repos."
)
@click.option(
    "--existing-only",
    "scan",
    flag_value="existing",
    multiple=True,
    help="Only repos with .pre-commit-config.d/.",
)
@click.option("--dry-run", is_flag=True, default=False, help="Print without writing.")
@options.recursive
def render(
    *,
    config_dir: str | None,
    root: str,
    scan: tuple[str, ...],
    dry_run: bool,
    recursive: bool,
) -> None:
    """Render .pre-commit-config.yaml for discovered repos."""
    run_render(
        config_dir=config_dir,
        root=root,
        scan=scan,
        dry_run=dry_run,
        recursive=recursive,
    )
