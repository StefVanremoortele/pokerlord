from dataclasses import dataclass
from typing import Optional


@dataclass
class CommandIntent:
    name: str
    args: dict
    target_hint: Optional[str] = None
    raw_text: str = ""
    timestamp: float = 0


@dataclass
class CommandRejection:
    reason: str
    original_text: str
    suggestions: list[str] = None

    def __post_init__(self):
        if self.suggestions is None:
            self.suggestions = []
