"""Hook file parsing, collection, and validation."""

import re
from pathlib import Path

from pcm.models import HookFile, SourceLevel

_FILENAME_RE = re.compile(r"^(\d{3})_(.+)\.(yaml|DISABLE)$")

_PRIORITY_RANGES: dict[SourceLevel, tuple[int, int]] = {
    SourceLevel.CENTRAL: (100, 999),
    SourceLevel.PROJECT: (10, 999),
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

        content = "" if is_disable else p.read_text()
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
