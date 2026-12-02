"""CLI commands for PCM — Pre-Commit Manager."""

import sys

import click
from loguru import logger

from pre_commit_manager.commands.check_install import check_install
from pre_commit_manager.commands.propose import propose
from pre_commit_manager.commands.render import render
from pre_commit_manager.commands.simplify import simplify
from pre_commit_manager.commands.update import update


def _setup_logging(logfile: str | None, loglevel: str) -> None:
    """Configure loguru: remove defaults, add stderr + optional file."""
    logger.remove()
    _ = logger.add(sys.stderr, level=loglevel.upper())
    if logfile:
        _ = logger.add(logfile, level=loglevel.upper())


@click.group()
@click.option("--logfile", default=None, help="Optional log file output.")
@click.option(
    "--loglevel", default="INFO", help="Log level (DEBUG, INFO, WARNING, ERROR)."
)
def cli(logfile: str | None, loglevel: str) -> None:
    """PCM — Pre-Commit Manager."""
    _setup_logging(logfile, loglevel)


for _command in (render, update, check_install, simplify, propose):
    cli.add_command(_command)
