"""Overlay bubble that shows recognized voice command text."""

from __future__ import annotations

import logging
import time

import win32api
import win32con
import win32gui
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

logger = logging.getLogger(__name__)

_PADDING_X = 16
_PADDING_Y = 12
_MARGIN = 24
_MAX_TEXT_LEN = 160
_DEFAULT_TEXT_SIZE = 14
_DEFAULT_DURATION_MS = 3000
_DEFAULT_POSITION = "top-center"
_ALLOWED_POSITIONS = {
    "top-left",
    "top-center",
    "top-right",
    "bottom-left",
    "bottom-center",
    "bottom-right",
}


class VoiceCommandOverlay(QWidget):
    """Singleton overlay bubble for recognized voice phrases."""

    def __init__(
        self,
        duration_seconds: float,
        position: str,
        text_size: int | None = None,
    ) -> None:
        super().__init__(None)
        self.setObjectName("voiceCommandOverlay")

        self._duration_ms = max(1000, min(10000, int(duration_seconds * 1000)))
        self._position = (
            position
            if isinstance(position, str) and position in _ALLOWED_POSITIONS
            else _DEFAULT_POSITION
        )
        self._text_size = (
            text_size
            if isinstance(text_size, int) and text_size > 0
            else _DEFAULT_TEXT_SIZE
        )

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._phrase_label = QLabel("")
        self._phrase_label.setWordWrap(True)
        self._phrase_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.NoTextInteraction
        )

        self._state_label = QLabel("")
        self._state_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.NoTextInteraction
        )

        font = QFont()
        font.setPointSize(self._text_size)
        self._phrase_label.setFont(font)

        state_font = QFont()
        state_font.setPointSize(max(self._text_size - 2, 10))
        self._state_label.setFont(state_font)

        layout = QVBoxLayout()
        layout.setContentsMargins(_PADDING_X, _PADDING_Y, _PADDING_X, _PADDING_Y)
        layout.setSpacing(4)
        layout.addWidget(self._phrase_label)
        layout.addWidget(self._state_label)
        self.setLayout(layout)

        self.setStyleSheet(
            "QWidget#voiceCommandOverlay {"
            "background-color: rgba(20, 26, 37, 230);"
            "border: none;"
            "border-radius: 10px;"
            "}"
            "QLabel {"
            "background: transparent;"
            "border: none;"
            "border-radius: 0px;"
            "color: #F5F7FA;"
            "}"
        )

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._hide_overlay)

        self.hide()

    def show_recognition(
        self, phrase_text: str, state: str, recognized_ts: float
    ) -> None:
        """Update and show the overlay for a finalized recognition event."""
        trimmed = phrase_text.strip()
        if not trimmed:
            trimmed = "<empty>"
        if len(trimmed) > _MAX_TEXT_LEN:
            trimmed = f"{trimmed[: _MAX_TEXT_LEN - 3]}..."

        state_normalized = "matched" if state == "matched" else "unmatched"
        state_text = (
            "Matched command" if state_normalized == "matched" else "No command match"
        )

        self._phrase_label.setText(trimmed)
        self._state_label.setText(state_text)
        if state_normalized == "matched":
            self._state_label.setStyleSheet("color: #9FE870;")
        else:
            self._state_label.setStyleSheet("color: #FFB36B;")

        self._reposition()
        self.show()
        self.raise_()

        self._hide_timer.start(self._duration_ms)

        latency_ms = (time.time() - recognized_ts) * 1000.0
        logger.info(
            "voice_overlay_render state=%s latency_ms=%.1f duration_ms=%d position=%s",
            state_normalized,
            latency_ms,
            self._duration_ms,
            self._position,
        )

    def _hide_overlay(self) -> None:
        self.hide()

    def _reposition(self) -> None:
        rect = self._resolve_target_work_rect()
        left, top, right, bottom = rect
        available_width = max(320, (right - left) - (_MARGIN * 2))
        self.setMaximumWidth(min(640, available_width))
        self.adjustSize()

        width = self.width()
        height = self.height()

        if self._position.endswith("left"):
            x = left + _MARGIN
        elif self._position.endswith("right"):
            x = right - width - _MARGIN
        else:
            x = left + ((right - left - width) // 2)

        if self._position.startswith("bottom"):
            y = bottom - height - _MARGIN
        else:
            y = top + _MARGIN

        self.move(x, y)

    @staticmethod
    def _resolve_target_work_rect() -> tuple[int, int, int, int]:
        """Return the monitor work rect for the current foreground window."""
        try:
            hwnd = win32gui.GetForegroundWindow()
            monitor = win32api.MonitorFromWindow(
                hwnd, win32con.MONITOR_DEFAULTTOPRIMARY
            )
            info = win32api.GetMonitorInfo(monitor)
            work_rect = info.get("Work")
            if isinstance(work_rect, tuple) and len(work_rect) == 4:
                return work_rect
        except Exception as exc:
            logger.debug("voice_overlay_monitor_resolve_failed error=%s", exc)

        primary = win32api.GetMonitorInfo(win32api.EnumDisplayMonitors()[0][0])
        return primary.get("Work", primary.get("Monitor", (0, 0, 1920, 1080)))
