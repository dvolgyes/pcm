"""Click options shared by several commands."""

from typing import Final

import click

config: Final = click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
root: Final = click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
recursive: Final = click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
