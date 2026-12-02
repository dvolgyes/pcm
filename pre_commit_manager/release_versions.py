"""Parse repository tags as release versions."""

import re

from packaging.version import VERSION_PATTERN, Version


_VERSION_RE = re.compile(rf"^(?:{VERSION_PATTERN})$", re.IGNORECASE | re.VERBOSE)


def parse_release_version(tag: str, *, stable_only: bool) -> Version | None:
    """Parse a release tag, optionally rejecting prereleases."""
    if tag.lower().startswith("untagged-") or _VERSION_RE.fullmatch(tag) is None:
        return None
    version = Version(tag)
    if stable_only and (version.is_prerelease or version.is_devrelease):
        return None
    return version
