"""Collect hook files from one directory."""

from pathlib import Path

from loguru import logger
from ruamel.yaml.error import YAMLError

from pre_commit_manager.hooks.filename import parse_hook_filename
from pre_commit_manager.hooks.sanitize import sanitize_yaml_text
from pre_commit_manager.hooks.schema import check_hook_schema
from pre_commit_manager.models import HookFile, SourceLevel
from pre_commit_manager.yamlio.load import load_text


def _read_content(path: Path) -> str | None:
    """Return sanitized YAML content, or ``None`` when it does not parse.

    Schema violations are logged but do not exclude the file.
    """
    content = sanitize_yaml_text(path.read_text(encoding="utf-8"))
    try:
        parsed = load_text(content)
    except YAMLError as e:
        logger.warning(f"Skipping malformed YAML in {path}: {e}")
        return None
    for msg in check_hook_schema(parsed, path.name):
        logger.warning(msg)
    return content


def _read_hook(path: Path, source: SourceLevel) -> HookFile | None:
    """Return the hook file at path, or ``None`` when it is not a valid hook."""
    try:
        priority, name, is_disable = parse_hook_filename(path.name)
    except ValueError:
        return None

    content = "" if is_disable else _read_content(path)
    if content is None:
        return None
    return HookFile(
        path=path,
        source=source,
        priority=priority,
        name=name,
        is_disable=is_disable,
        content=content,
    )


def collect_hooks(directory: Path | str, source: SourceLevel) -> list[HookFile]:
    """Collect all hook files from a directory."""
    directory = Path(directory)
    if not directory.is_dir():
        return []

    candidates = (
        _read_hook(p, source) for p in sorted(directory.iterdir()) if p.is_file()
    )
    return [hook for hook in candidates if hook is not None]
