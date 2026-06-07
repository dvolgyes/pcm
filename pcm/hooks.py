"""Hook file parsing, collection, and validation."""

import re
from pathlib import Path
from typing import cast

from loguru import logger
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from pcm.models import HookFile, SourceLevel

_FILENAME_RE = re.compile(r"^(\d{3})_(.+)\.(yaml|DISABLE)$")

# Unicode characters that look like YAML syntax chars but cause parse failures.
_UNICODE_SANITIZE: list[tuple[str, str]] = [
    ("\u2018", "'"),  # LEFT SINGLE QUOTATION MARK
    ("\u2019", "'"),  # RIGHT SINGLE QUOTATION MARK
    ("\u201c", '"'),  # LEFT DOUBLE QUOTATION MARK
    ("\u201d", '"'),  # RIGHT DOUBLE QUOTATION MARK
    ("\u2013", "-"),  # EN DASH
    ("\u2014", "-"),  # EM DASH
    ("\u2011", "-"),  # NON-BREAKING HYPHEN
    ("\u2012", "-"),  # FIGURE DASH
    ("\u00ad", "-"),  # SOFT HYPHEN
]


def sanitize_yaml_text(text: str) -> str:
    """Replace ambiguous Unicode lookalikes with their ASCII equivalents."""
    for src, dst in _UNICODE_SANITIZE:
        text = text.replace(src, dst)
    return text


def _check_hook_ids(filename: str, repo: str, hooks: object) -> list[str]:
    """Return hook id schema violations for one repo entry."""
    if not isinstance(hooks, list):
        return [f"{filename}: repo {repo!r} 'hooks' must be a list"]

    return [
        f"{filename}: repo {repo!r} hook {hook_index} missing required key 'id'"
        for hook_index, hook in enumerate(hooks)
        if not isinstance(hook, dict) or "id" not in hook
    ]


def _check_repo_entry(filename: str, index: int, entry: object) -> list[str]:
    """Return schema violations for one repo entry."""
    if not isinstance(entry, dict):
        return [f"{filename}: entry {index} must be a mapping"]

    entry_dict = cast("dict[str, object]", entry)
    if "repo" not in entry_dict:
        return [f"{filename}: entry {index} missing required key 'repo'"]

    repo = str(entry_dict["repo"])
    if repo in {"local", "meta"}:
        return []
    if "hooks" not in entry_dict:
        return [f"{filename}: repo {repo!r} missing required key 'hooks'"]
    return _check_hook_ids(filename, repo, entry_dict["hooks"])


def _schema_entries(data: object, filename: str) -> tuple[list[object], list[str]]:
    """Return repo entries and top-level schema violations."""
    if isinstance(data, list):
        return data, []

    if not (isinstance(data, dict) and "repos" in data):
        return [], [f"{filename}: top-level must be a list of repo entries"]

    entries = data["repos"]
    if not isinstance(entries, list):
        return [], [f"{filename}: 'repos' must be a list of repo entries"]
    return entries, []


def check_hook_schema(data: object, filename: str) -> list[str]:
    """Return schema violation messages for a parsed hook YAML file."""
    entries, top_level_violations = _schema_entries(data, filename)
    if top_level_violations:
        return top_level_violations

    violations: list[str] = []
    for index, entry in enumerate(entries):
        violations.extend(_check_repo_entry(filename, index, entry))
    return violations


_PRIORITY_RANGES: dict[SourceLevel, tuple[int, int]] = {
    SourceLevel.CENTRAL: (0, 999),
    SourceLevel.PROJECT: (0, 999),
    SourceLevel.LOCAL: (0, 999),
}


def parse_hook_filename(filename: str) -> tuple[int, str, bool]:
    """Parse a hook filename into (priority, full_stem, is_disable)."""
    m = _FILENAME_RE.match(filename)
    if not m:
        msg = f"Invalid hook filename: {filename!r} (expected NNN_name.yaml or NNN_name.DISABLE)"
        raise ValueError(msg)
    priority = int(m.group(1))
    full_stem = f"{m.group(1)}_{m.group(2)}"
    is_disable = m.group(3) == "DISABLE"
    return priority, full_stem, is_disable


def collect_hooks(directory: Path | str, source: SourceLevel) -> list[HookFile]:
    """Collect all hook files from a directory."""
    directory = Path(directory)
    if not directory.is_dir():
        return []

    hooks: list[HookFile] = []
    for p in sorted(directory.iterdir()):
        if not p.is_file():
            continue
        try:
            priority, name, is_disable = parse_hook_filename(p.name)
        except ValueError:
            continue

        if is_disable:
            content = ""
        else:
            content = sanitize_yaml_text(p.read_text())
            try:
                parsed = YAML().load(content)
            except YAMLError as e:
                logger.warning(f"Skipping malformed YAML in {p}: {e}")
                continue
            for msg in check_hook_schema(parsed, p.name):
                logger.warning(msg)
        hooks.append(
            HookFile(
                path=p,
                source=source,
                priority=priority,
                name=name,
                is_disable=is_disable,
                content=content,
            )
        )
    return hooks


def validate_hooks(hooks: list[HookFile]) -> None:
    """Validate hooks: check priority ranges and same-level conflicts."""
    # Check priority ranges
    for h in hooks:
        lo, hi = _PRIORITY_RANGES[h.source]
        if not (lo <= h.priority <= hi):
            msg = f"Hook {h.path.name!r}: priority {h.priority} out of range [{lo}, {hi}] for {h.source.value}"
            raise ValueError(msg)

    # Check same-level conflicts (same name + same source with both .yaml and .DISABLE)
    seen: dict[tuple[str, SourceLevel], HookFile] = {}
    for h in hooks:
        key = (h.name, h.source)
        if key in seen and seen[key].is_disable != h.is_disable:
            msg = f"Conflict: {h.name!r} has both .yaml and .DISABLE at {h.source.value} level"
            raise ValueError(msg)
        seen[key] = h
