"""Locate the repo entry sequence in supported YAML shapes."""

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq


def raw_repos(loaded: object) -> object:
    """Return the unvalidated repo entries of a hook file or config document.

    A hook file is either a bare list of repo entries or a mapping with ``repos``.
    """
    if is_seq(loaded):
        return loaded
    if is_map(loaded):
        return loaded.get("repos", [])
    return []
