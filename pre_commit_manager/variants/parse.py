"""Parse editor output for manual variant resolution."""

from pre_commit_manager.yamlio.load import load_text


def parse_editor_result(text: str) -> object:
    """Parse editor output: strip comment lines, parse remaining as YAML."""
    if not text or not text.strip():
        return None

    content = "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    ).strip()
    if not content:
        return None
    return load_text(content)
