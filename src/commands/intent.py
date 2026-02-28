"""CommandIntent definition.

Immutable data type representing a parsed user command.  Produced by
``CommandController.process_text()`` when recognized text matches a
vocabulary entry.

Fields
------
intent_name : str
    Canonical identifier (e.g. ``"fold"``).
parameters : dict
    Key/value pairs extracted from the phrase (may be empty).
target_hint : str | None
    Optional platform, window, or table hint.
raw_text : str
    The original recognized text before normalization.
timestamp : float
    ``time.time()`` at the moment the intent was created.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandIntent:
    """An immutable, parsed command intent."""

    intent_name: str
    parameters: dict
    target_hint: str | None
    raw_text: str
    timestamp: float

    def __repr__(self) -> str:
        return (
            f"CommandIntent("
            f"intent_name={self.intent_name!r}, "
            f"parameters={self.parameters!r}, "
            f"target_hint={self.target_hint!r}, "
            f"raw_text={self.raw_text!r}, "
            f"timestamp={self.timestamp!r})"
        )
