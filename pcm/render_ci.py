"""Collect and serialize CI settings for rendered configurations."""


def add_ci_skip_entries(ci_section: dict[str, dict[str, None]], loaded: object) -> None:
    """Accumulate ci.skip entries in first-seen render order."""
    if not isinstance(loaded, dict):
        return

    ci_obj = loaded.get("ci")
    if not isinstance(ci_obj, dict):
        return

    skip_obj = ci_obj.get("skip")
    if not isinstance(skip_obj, list):
        return

    for skip_item in skip_obj:
        ci_section["skip"].setdefault(str(skip_item), None)
