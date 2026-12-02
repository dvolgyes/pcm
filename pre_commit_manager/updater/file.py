"""Update the rev fields of one hook file."""

from pathlib import Path

from loguru import logger
from ruamel.yaml.error import YAMLError

from pre_commit_manager.hooks import sanitize_yaml_text
from pre_commit_manager.updater.entry import update_entry_rev
from pre_commit_manager.yamlio.make import make_codec
from pre_commit_manager.yamlio.repos import repo_entries
from pre_commit_manager.yamlio.text import dump_text


def update_rev_in_file(hook_file: Path | str, new_rev: str) -> bool:
    """Update the rev field in a hook YAML file.

    Returns:
        Whether the file changed; ``.DISABLE`` and malformed files never change.
    """
    hook_file = Path(hook_file)
    if hook_file.suffix == ".DISABLE":
        return False

    codec = make_codec(explicit_start=True, preserve_quotes=True)
    content = sanitize_yaml_text(hook_file.read_text(encoding="utf-8"))
    try:
        data = codec.load(content)
    except YAMLError as e:
        logger.warning(f"Skipping malformed file {hook_file}: {e}")
        return False

    changed = [update_entry_rev(entry, new_rev) for entry in repo_entries(data)]
    if any(changed):
        _ = hook_file.write_text(dump_text(codec, data), encoding="utf-8")
    return any(changed)
