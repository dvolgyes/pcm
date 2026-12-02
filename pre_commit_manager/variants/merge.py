"""Merge resolved variant properties into one hook entry."""

from collections.abc import Mapping

from pre_commit_manager.variants.missing import MISSING


def merge_hook_entry(
    hook_id: str, common: Mapping[str, object], resolutions: Mapping[str, object]
) -> dict[str, object]:
    """Combine hook_id + common properties + resolved diffs into a final hook entry.

    A resolution to the ``MISSING`` marker leaves the property out.
    """
    result: dict[str, object] = {"id": hook_id}
    result.update(common)
    result.update(
        {name: value for name, value in resolutions.items() if value is not MISSING}
    )
    return result
