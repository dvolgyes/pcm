"""Delete one hook from a YAML file."""

from pathlib import Path

from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq
from pre_commit_manager.yamlio.make import make_codec
from pre_commit_manager.yamlio.repos import repo_entries
from pre_commit_manager.yamlio.text import dump_text


def _without_hook(hooks: object, hook_id: str) -> tuple[list[object], bool]:
    """Return hooks without hook_id and whether any hook was removed."""
    if not is_seq(hooks):
        return [], False

    kept = [h for h in hooks if not (is_map(h) and str(h.get("id", "")) == hook_id)]
    return kept, len(kept) != len(hooks)


def _entries_without_hook(
    entries: list[dict[str, object]], repo_url: str, hook_id: str
) -> tuple[list[dict[str, object]], bool]:
    """Return entries with one hook removed and whether anything changed.

    A matching repo entry left without hooks is dropped.
    """
    modified = False
    kept: list[dict[str, object]] = []
    for entry in entries:
        if str(entry.get("repo", "")) != repo_url:
            kept.append(entry)
            continue

        hooks, changed = _without_hook(entry.get("hooks", []), hook_id)
        modified = changed or modified
        if hooks:
            entry["hooks"] = hooks
            kept.append(entry)
    return kept, modified


def delete_hook_from_file(file_path: Path, repo_url: str, hook_id: str) -> bool:
    """Remove a specific hook from a YAML file.

    Removes the repo entry if no hooks remain. Deletes the file if empty.

    Returns:
        Whether the file was modified.
    """
    if not file_path.is_file():
        return False

    codec = make_codec()
    data = codec.load(file_path.read_text(encoding="utf-8"))
    kept, modified = _entries_without_hook(repo_entries(data), repo_url, hook_id)
    if not modified:
        return False
    if not kept:
        file_path.unlink()
        return True

    if is_map(data) and "repos" in data:
        data["repos"] = kept
        out: object = data
    else:
        out = kept
    _ = file_path.write_text(dump_text(codec, out), encoding="utf-8")
    return True
