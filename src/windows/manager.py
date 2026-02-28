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
class WindowInfo:
    """Information about an open window."""

    hwnd: int
    title: str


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
