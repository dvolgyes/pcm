"""Write accepted hooks into a proposal file."""

from pathlib import Path

from pre_commit_manager.yamlio.ids import hook_ids
from pre_commit_manager.yamlio.is_seq import is_seq
from pre_commit_manager.yamlio.make import make_codec
from pre_commit_manager.yamlio.repos import repo_entries
from pre_commit_manager.yamlio.text import dump_text

_REVLESS = frozenset({"local", "meta"})


def _add_hooks(
    entries: list[dict[str, object]],
    repo_url: str,
    rev: str,
    hooks: list[dict[str, object]],
) -> None:
    """Append hooks to the repo entry of repo_url, creating it when absent.

    ``local`` and ``meta`` entries never carry a rev.
    """
    entry: dict[str, object] | None = next(
        (e for e in entries if str(e.get("repo", "")) == repo_url), None
    )
    if entry is None:
        entry = {"repo": repo_url, "hooks": []}
        entries.append(entry)

    current = entry.get("hooks", [])
    entry["hooks"] = [*(current if is_seq(current) else []), *hooks]
    if repo_url in _REVLESS:
        _ = entry.pop("rev", None)
    elif rev:
        entry["rev"] = rev


def merge_hooks_into_file(
    target_path: Path, repo_url: str, rev: str, new_hooks: list[dict[str, object]]
) -> None:
    """Create or append hooks to a proposal file, skipping duplicates by hook_id."""
    codec = make_codec()
    entries = (
        repo_entries(codec.load(target_path.read_text(encoding="utf-8")))
        if target_path.is_file()
        else []
    )
    existing = hook_ids(entries)
    hooks = [h for h in new_hooks if str(h.get("id", "")) not in existing]
    if not hooks:
        return

    _add_hooks(entries, repo_url, rev, hooks)
    _ = target_path.write_text(dump_text(codec, entries), encoding="utf-8")
