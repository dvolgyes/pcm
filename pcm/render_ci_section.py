"""Serialize the CI section for rendered configurations."""

import io

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedSeq


def dump_ci_section(yaml: YAML, ci_section: dict[str, dict[str, None]]) -> str:
    """Serialize ci config with skip entries in compact list form."""
    skip = CommentedSeq(list(ci_section["skip"]))
    skip.fa.set_flow_style()
    doc: dict[str, object] = {"ci": {"skip": skip}}
    buf = io.StringIO()
    yaml.dump(doc, buf)
    return buf.getvalue().rstrip("\n")
