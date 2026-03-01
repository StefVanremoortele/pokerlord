"""Overlay widget that draws a coloured border around the active poker window."""

import logging

import win32gui
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

logger = logging.getLogger(__name__)

_POLL_INTERVAL_MS = 50  # timer cadence — 20 fps is smooth enough for a border
_DEFAULT_COLOR = "#000080"  # navy blue
_DEFAULT_THICKNESS = 4  # px


class ActiveWindowBorder(QWidget):
    """Frameless, always-on-top, click-through overlay that highlights one window.

    Appearance is driven by the ``active_window_border`` section of
    ``config.json``::

        "active_window_border": {
            "color": "#000080",
            "thickness": 4
        }

    ``color`` accepts any CSS color string (hex, named, rgb(...)).
    ``thickness`` is in pixels.

    Call :meth:`set_target` with a window handle to start tracking.  The
    overlay repositions itself every 50 ms to follow the target, even if it
    is moved or resized.  Passing ``None`` (or losing the target window)
    hides the overlay.
    """

    def __init__(self, config_store, window_manager) -> None:
        super().__init__(None)
        self._target_hwnd: int | None = None
        self._config_store = config_store
        self._window_manager = window_manager

        # Read appearance from config; fall back to defaults if absent.
        self._reload_appearance()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool  # no taskbar entry
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._track)
        self._timer.start(_POLL_INTERVAL_MS)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def _reload_appearance(self) -> None:
        """Read color and thickness from config, falling back to defaults."""
        cfg = self._config_store.get("active_window_border", {})
        color_str = cfg.get("color", _DEFAULT_COLOR)
        self._color = QColor(color_str)
        if not self._color.isValid():
            logger.warning(
                "ActiveWindowBorder: invalid color %r, using default.", color_str
            )
            self._color = QColor(_DEFAULT_COLOR)
        self._thickness = int(cfg.get("thickness", _DEFAULT_THICKNESS))
        if self._thickness < 1:
            self._thickness = 1

    def set_target(self, hwnd: int | None) -> None:
        """Point the border at *hwnd*, or hide it when *hwnd* is ``None``."""
        self._target_hwnd = hwnd
        if hwnd is None:
            self.hide()
        else:
            self._track()  # reposition immediately, don't wait for timer

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _track(self) -> None:
        """Reposition the overlay to match the current rect of the target.

        Also auto-switches the target when a tracked poker window gains
        foreground focus — this handles manual clicks without needing F5/F6.
        """
        # --- auto-detect manual window focus ---------------------------------
        try:
            fg_hwnd = win32gui.GetForegroundWindow()
            tracked = {w.hwnd for w in self._window_manager.get_all_windows()}
            if fg_hwnd in tracked:
                if fg_hwnd != self._target_hwnd:
                    self._target_hwnd = fg_hwnd
            else:
                # Hide indicator whenever focus leaves tracked poker windows.
                if self.isVisible():
                    self.hide()
                return
        except Exception:
            pass
        # ---------------------------------------------------------------------

        if self._target_hwnd is None:
            return

        if not win32gui.IsWindow(self._target_hwnd):
            logger.debug(
                "ActiveWindowBorder: target hwnd=%d gone, hiding.", self._target_hwnd
            )
            self._target_hwnd = None
            self.hide()
            return

        try:
            left, top, right, bottom = win32gui.GetWindowRect(self._target_hwnd)
            new_geo = (left, top, right - left, bottom - top)
            if (self.x(), self.y(), self.width(), self.height()) != new_geo:
                self.setGeometry(*new_geo)
                self.update()  # force repaint on every geometry change
            if not self.isVisible():
                self.show()
        except Exception as exc:
            logger.warning("ActiveWindowBorder: could not read rect: %s", exc)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)

        # Clear the entire widget to transparent first so stale pixels
        # from a previous (larger) geometry don't bleed through on resize.
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.fillRect(self.rect(), Qt.GlobalColor.transparent)

        # Draw the border outline.
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        pen = QPen(self._color, self._thickness)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        half = self._thickness // 2
        painter.drawRect(
            half,
            half,
            self.width() - self._thickness,
            self.height() - self._thickness,
        )
