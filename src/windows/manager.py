"""Window and monitor discovery."""

import logging
import sys
import time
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
    platform: str | None = None
    is_active: bool = False
    last_focused: float = 0.0


class WindowManager:
    """Manages the state of tracked windows."""

    def __init__(self):
        self._windows: dict[int, Window] = {}
        self._active_hwnd: int | None = None
        self._first_seen_seq: dict[int, int] = {}
        self._next_seen_seq = 0
        self._cycle_order_hwnds: list[int] = []

    def update_windows(self, windows: list[Window]) -> None:
        """Replace the tracked window list and refresh the active-window state."""
        previous = self._windows
        rebuilt: dict[int, Window] = {}

        for w in windows:
            prev = previous.get(w.hwnd)
            if w.hwnd not in self._first_seen_seq:
                self._first_seen_seq[w.hwnd] = self._next_seen_seq
                self._next_seen_seq += 1

            rebuilt[w.hwnd] = Window(
                hwnd=w.hwnd,
                title=w.title,
                platform=w.platform
                if w.platform is not None
                else (prev.platform if prev else None),
                is_active=False,
                last_focused=(
                    prev.last_focused if prev is not None else w.last_focused
                ),
            )

        self._windows = rebuilt

        existing_cycle = [hwnd for hwnd in self._cycle_order_hwnds if hwnd in rebuilt]
        for hwnd in rebuilt:
            if hwnd not in existing_cycle:
                existing_cycle.append(hwnd)
        self._cycle_order_hwnds = existing_cycle

        # Prune first-seen entries for windows no longer tracked.
        tracked_hwnds = set(rebuilt.keys())
        stale_hwnds = [
            hwnd for hwnd in self._first_seen_seq if hwnd not in tracked_hwnds
        ]
        for hwnd in stale_hwnds:
            del self._first_seen_seq[hwnd]

        self._update_active_window()

    def get_active_window(self) -> Window | None:
        """Return the currently active tracked window, or None."""
        if self._active_hwnd is not None:
            return self._windows.get(self._active_hwnd)
        return None

    def get_all_windows(self) -> list[Window]:
        """Return all tracked windows in insertion order."""
        return list(self._windows.values())

    def get_windows_in_chronological_order(self) -> list[Window]:
        """Return tracked windows in stable first-seen order."""
        ordered_hwnds = sorted(
            self._windows.keys(),
            key=lambda hwnd: self._first_seen_seq.get(hwnd, sys.maxsize),
        )
        return [self._windows[hwnd] for hwnd in ordered_hwnds]

    def set_cycle_order(self, ordered_hwnds: list[int]) -> None:
        """Set explicit cycle order using the current tiling order."""
        seen: set[int] = set()
        normalized: list[int] = []

        for hwnd in ordered_hwnds:
            if hwnd in self._windows and hwnd not in seen:
                normalized.append(hwnd)
                seen.add(hwnd)

        for hwnd in self._windows:
            if hwnd not in seen:
                normalized.append(hwnd)

        self._cycle_order_hwnds = normalized

    def get_windows_in_cycle_order(self) -> list[Window]:
        """Return tracked windows in explicit cycle order."""
        ordered = [
            self._windows[hwnd]
            for hwnd in self._cycle_order_hwnds
            if hwnd in self._windows
        ]
        if ordered:
            return ordered
        return self.get_windows_in_chronological_order()

    def set_windows_order(self, ordered: list[Window]) -> None:
        """Rebuild the internal window dict in the given order.

        Subsequent calls to get_all_windows() will reflect this order.
        """
        self._windows = {w.hwnd: w for w in ordered}

    def _update_active_window(self) -> None:
        """Sync is_active flags with the current OS foreground window."""
        try:
            active_hwnd = win32gui.GetForegroundWindow()
            if active_hwnd in self._windows:
                now = time.time()
                active_changed = self._active_hwnd != active_hwnd
                if self._active_hwnd != active_hwnd:
                    self._active_hwnd = active_hwnd
                    logger.debug(
                        "Active window changed to: %s (hwnd=%d)",
                        self._windows[active_hwnd].title,
                        active_hwnd,
                    )
                # Set is_active=True on the foreground window, False on all others.
                for hwnd, window in self._windows.items():
                    last_focused = window.last_focused
                    if hwnd == active_hwnd and (active_changed or last_focused <= 0):
                        last_focused = now
                    self._windows[hwnd] = Window(
                        hwnd=window.hwnd,
                        title=window.title,
                        platform=window.platform,
                        is_active=(hwnd == active_hwnd),
                        last_focused=last_focused,
                    )
            else:
                # Foreground window is not a tracked window — clear active state.
                if self._active_hwnd is not None:
                    logger.debug(
                        "Foreground window (hwnd=%d) is not tracked; clearing active state.",
                        active_hwnd,
                    )
                self._active_hwnd = None
                for hwnd, window in self._windows.items():
                    if window.is_active:
                        self._windows[hwnd] = Window(
                            hwnd=window.hwnd,
                            title=window.title,
                            platform=window.platform,
                            is_active=False,
                            last_focused=window.last_focused,
                        )
        except Exception as e:
            logger.error("Could not get active window: %s", e)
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


def list_windows(title_substring: str | None = None) -> list[Window]:
    """Enumerate all visible, non-minimized windows with titles.

    Args:
        title_substring (str, optional):
            If provided, only returns windows whose titles contain this
            (case-insensitive) substring. Defaults to None.

    Returns:
        list[Window]: List of selectable windows.
    """
    windows: list[Window] = []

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
        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)

        # Skip tool windows
        if ex_style & win32con.WS_EX_TOOLWINDOW:
            return

        windows.append(Window(hwnd=hwnd, title=title))

    win32gui.EnumWindows(_window_enum_callback, None)
    logger.debug("Discovered %d selectable windows.", len(windows))
    return windows
