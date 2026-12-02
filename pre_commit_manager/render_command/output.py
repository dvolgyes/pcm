"""Write or show one rendered config."""

import sys
from pathlib import Path

from loguru import logger

from pre_commit_manager.command_utils import ensure_local_in_gitignore
from pre_commit_manager.render_writer import write_config


def emit_render(repo: Path, output: str, *, dry_run: bool) -> None:
    """Write the rendered config, or print it to stdout in dry-run mode."""
    target = repo / ".pre-commit-config.yaml"
    if dry_run:
        _ = sys.stdout.write(f"--- {target} ---\n{output}\n")
        return

    write_config(target, output)
    ensure_local_in_gitignore(repo)
    logger.info(f"  Wrote: {target}")
