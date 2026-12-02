"""Properties that differ across hook entries."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PropertyVariant:
    """A single property that differs across hook entries.

    :ivar property_name: Hook property key.
    :ivar values: ``(repr of value, count)`` pairs sorted by count, descending.
    :ivar most_frequent: Value with the highest count.
    :ivar longest: Value with the longest repr.
    """

    property_name: str
    values: list[tuple[str, int]]
    most_frequent: object
    longest: object
