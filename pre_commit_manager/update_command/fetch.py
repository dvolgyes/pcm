"""Signature of latest-tag lookups."""

from collections.abc import Callable

type FetchLatestTag = Callable[[str], str | None]
