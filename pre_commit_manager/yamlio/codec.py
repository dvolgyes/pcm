"""Typed interface of a round-trip YAML codec."""

from typing import Protocol, TextIO


class Codec(Protocol):
    """Load and dump YAML documents without exposing untyped library members."""

    def load(self, _stream: str, /) -> object:
        """Parse one YAML document."""
        ...

    def dump(self, _data: object, _stream: TextIO, /) -> object:
        """Serialize one YAML document into a text stream."""
        ...
