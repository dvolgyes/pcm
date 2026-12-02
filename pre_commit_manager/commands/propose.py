"""The propose command."""

import click

from pre_commit_manager.commands import options
from pre_commit_manager.propose_command import run_propose


@click.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    required=True,
    help="Central hooks directory (where proposals are written).",
)
@options.root
@options.recursive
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
    *,
    config_dir: str,
    root: str,
    recursive: bool,
    accept_all: bool,
    min_count: int,
    merge_variants: bool,
) -> None:
    """Propose promoting common hooks to central config."""
    run_propose(
        config_dir=config_dir,
        root=root,
        recursive=recursive,
        accept_all=accept_all,
        min_count=min_count,
        merge_variants=merge_variants,
    )
