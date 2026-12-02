"""Parse hook filenames."""

import re

_FILENAME_RE = re.compile(r"^(\d{3})_(.+)\.(yaml|DISABLE)$")


def parse_hook_filename(filename: str) -> tuple[int, str, bool]:
    """Parse a hook filename into (priority, full_stem, is_disable)."""
    m = _FILENAME_RE.match(filename)
    if not m:
        msg = (
            f"Invalid hook filename: {filename!r} "
            "(expected NNN_name.yaml or NNN_name.DISABLE)"
        )
        raise ValueError(msg)
    priority = int(m.group(1))
    full_stem = f"{m.group(1)}_{m.group(2)}"
    is_disable = m.group(3) == "DISABLE"
    return priority, full_stem, is_disable
