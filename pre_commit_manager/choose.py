"""Ask the user to pick one of several short answers."""

from collections.abc import Sequence
from typing import cast

import click


def choose(text: str, choices: Sequence[str], *, default: str) -> str:
    """Prompt until one of the choices is entered, ignoring case."""
    return cast(
        "str",
        click.prompt(
            text, type=click.Choice(choices, case_sensitive=False), default=default
        ),
    )
