"""Kits: each one translates what a discipline publishes into parts and elements of the neutral model."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class KitResult:
    """What a kit built, and what it could not build for lack of data (never guessed)."""

    parts: tuple = ()
    elements: tuple = ()
    matters: tuple = ()
    requests: tuple = field(default_factory=tuple)  # contracts.envelope.Request: questions for the owner
