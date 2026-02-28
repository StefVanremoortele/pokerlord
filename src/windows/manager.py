"""Window and monitor discovery."""

import logging
import sys
from dataclasses import dataclass
from typing import Any

import win32api
import win32con
import win32gui

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MonitorInfo:
    """Information about a connected monitor."""

    index: int
    handle: int
    device_name: str
    full_rect: tuple[int, int, int, int]  # (left, top, right, bottom)
    work_rect: tuple[int, int, int, int]  # (left, top, right, bottom)


@dataclass(frozen=True)
class Window:
    """Represents a managed window and its state."""

    hwnd: int
    title: str
    is_active: bool = False
    last_focused: float = 0.0


class WindowManager:
    """Manages the state of tracked windows."""

    def __init__(self):
        self._windows: dict[int, Window] = {}
        self._active_hwnd: int | None = None

    def update_windows(self, windows: list[WindowInfo]) -> None:
        """Update the list of tracked windows."""
        self._windows = {w.hwnd: Window(hwnd=w.hwnd, title=w.title) for w in windows}
        self._update_active_window()

    def get_active_window(self) -> Window | None:
        """Return the active window."""
        if self._active_hwnd:
            return self._windows.get(self._active_hwnd)
        return None

    def get_all_windows(self) -> list[Window]:
        """Return all tracked windows."""
        return list(self._windows.values())

    def _update_active_window(self) -> None:
        """Update which window is considered active."""
        try:
            active_hwnd = win32gui.GetForegroundWindow()
            if active_hwnd in self._windows:
                if self._active_hwnd != active_hwnd:
                    self._active_hwnd = active_hwnd
                    logger.debug(
                        f"Active window changed to: {self._windows[active_hwnd].title}"
                    )
                # Update all windows' active state
                for hwnd, window in self._windows.items():
                    self._windows[hwnd] = Window(
                        hwnd=window.hwnd,
                        title=window.title,
                        is_active=(hwnd == active_hwnd),
                        last_focused=window.last_focused,  # Keep old value for now
                    )
        except Exception as e:
            logger.error(f"Could not get active window: {e}")
            self._active_hwnd = None


def list_monitors() -> list[MonitorInfo]:
    """Enumerate all connected monitors and return their info.

    Returns:
        list[MonitorInfo]: List of monitor info objects.
    """
    monitors = []
    monitor_handles = win32api.EnumDisplayMonitors()

    for i, h_monitor in enumerate(monitor_handles):
        info = win32api.GetMonitorInfo(h_monitor[0])
        monitors.append(
            MonitorInfo(
                index=i,
                handle=h_monitor[0],
                device_name=info["Device"],
                full_rect=info["Monitor"],
                work_rect=info["Work"],
            )
        )

    logger.debug(f"Discovered {len(monitors)} monitors.")
    for m in monitors:
        logger.debug(f"Monitor {m.index}: {m.device_name}, work_area={m.work_rect}")
    return monitors


def list_windows(title_substring: str | None = None) -> list[WindowInfo]:
    """Enumerate all visible, non-minimized windows with titles.

    Args:
        title_substring (str, optional):
            If provided, only returns windows whose titles contain this
            (case-insensitive) substring. Defaults to None.

    Returns:
        list[WindowInfo]: List of selectable windows.
    """
    windows = []

    def _window_enum_callback(hwnd: int, extra: Any) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        if win32gui.IsIconic(hwnd):  # Minimized
            return

        title = win32gui.GetWindowText(hwnd)
        if not title:
            return

        # If a substring is provided, filter by it
        if title_substring and title_substring.lower() not in title.lower():
            return

        # Filter out some common system windows that are technically visible but not useful
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)

        # Skip tool windows
        if ex_style & win32con.WS_EX_TOOLWINDOW:
            return

        windows.append(WindowInfo(hwnd=hwnd, title=title))

    win32gui.EnumWindows(_window_enum_callback, None)
    logger.debug(f"Discovered {len(windows)} selectable windows.")
    return windows
