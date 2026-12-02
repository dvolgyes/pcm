"""Replace one hook entry in a YAML file."""

from pathlib import Path

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq
from pre_commit_manager.yamlio.make import make_codec
from pre_commit_manager.yamlio.repos import repo_entries
from pre_commit_manager.yamlio.text import dump_text


def _replace(hooks: object, hook_id: str, new_entry: dict[str, object]) -> None:
    """Replace the first hook entry with hook_id in a hooks list."""
    if not is_seq(hooks):
        return

    for index, hook in enumerate(hooks):
        if is_map(hook) and str(hook.get("id", "")) == hook_id:
            hooks[index] = new_entry
            return


def rewrite_hook_in_file(
    file_path: Path, repo_url: str, hook_id: str, new_entry: dict[str, object]
) -> None:
    """Rewrite a specific hook entry in a YAML file with a new entry dict."""
    codec = make_codec()
    data = codec.load(file_path.read_text(encoding="utf-8"))
    if data is None:
        return

    for entry in repo_entries(data):
        if str(entry.get("repo", "")) == repo_url:
            _replace(entry.get("hooks", []), hook_id, new_entry)

    _ = file_path.write_text(dump_text(codec, data), encoding="utf-8")
