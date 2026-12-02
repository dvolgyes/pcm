"""Replace Unicode lookalikes that break YAML parsing."""

_UNICODE_SANITIZE: tuple[tuple[str, str], ...] = (
    ("\u2018", "'"),  # LEFT SINGLE QUOTATION MARK
    ("\u2019", "'"),  # RIGHT SINGLE QUOTATION MARK
    ("\u201c", '"'),  # LEFT DOUBLE QUOTATION MARK
    ("\u201d", '"'),  # RIGHT DOUBLE QUOTATION MARK
    ("\u2013", "-"),  # EN DASH
    ("\u2014", "-"),  # EM DASH
    ("\u2011", "-"),  # NON-BREAKING HYPHEN
    ("\u2012", "-"),  # FIGURE DASH
    ("\u00ad", "-"),  # SOFT HYPHEN
)


def sanitize_yaml_text(text: str) -> str:
    """Replace ambiguous Unicode lookalikes with their ASCII equivalents."""
    for src, dst in _UNICODE_SANITIZE:
        text = text.replace(src, dst)
    return text
