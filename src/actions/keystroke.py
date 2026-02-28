"""KeystrokeAction domain type."""

from dataclasses import dataclass, field


@dataclass
class KeystrokeAction:
    """A request to send an ordered sequence of keystrokes to a target window.

    Attributes:
        keystrokes: Ordered list of key names or single characters to send
            (e.g. ``["f"]``, ``["F1"]``, ``["r", "enter"]``).
        target: Target window handle (hwnd).  When ``None`` the dispatcher
            resolves the target from the currently active tracked window.
    """

    keystrokes: list[str] = field(default_factory=list)
    target: int | None = None
