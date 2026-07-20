"""Collect and serialize CI settings for rendered configurations."""

import io

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedSeq


def _add_ci_skip_entries(
    ci_section: dict[str, dict[str, None]], loaded: object
) -> None:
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


def _dump_ci_section(yaml: YAML, ci_section: dict[str, dict[str, None]]) -> str:
    """Serialize ci config with skip entries in compact list form."""
    skip = CommentedSeq(list(ci_section["skip"]))
    skip.fa.set_flow_style()
    doc: dict[str, object] = {"ci": {"skip": skip}}
    buf = io.StringIO()
    yaml.dump(doc, buf)
    return buf.getvalue().rstrip("\n")
