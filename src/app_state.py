"""Global application state controller."""

import logging
from typing import Literal

from src.windows.manager import WindowManager

logger = logging.getLogger(__name__)

AppStatus = Literal["idle", "error"]


class AppState:
    def __init__(self) -> None:
        self.status: AppStatus = "idle"
        self._listeners: list = []
        self.window_manager: WindowManager = WindowManager()

    def set_idle(self) -> None:
        """Transition to idle state."""
        self.status = "idle"
        logger.info("AppState -> idle")
        self._notify()

    def set_error(self, subsystem: str, exc: Exception) -> None:
        """Transition to error state, logging the failing subsystem and exception."""
        self.status = "error"
        logger.error(
            "AppState -> error | subsystem=%s | %s: %s",
            subsystem,
            type(exc).__name__,
            exc,
        )
        self._notify()

    def add_listener(self, callback) -> None:
        """Register a callback(status: str) invoked on every state change."""
        self._listeners.append(callback)

    def _notify(self) -> None:
        for cb in self._listeners:
            try:
                cb(self.status)
            except Exception as exc:
                logger.warning("State listener raised: %s", exc)
