"""Window and monitor discovery."""

import ctypes
import ctypes.wintypes
import logging
import sys
import time
from dataclasses import dataclass
from typing import Any

import win32api
import win32con
import win32gui
import win32process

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

    def set_active_hwnd(self, hwnd: int) -> None:
        """Directly record hwnd as the active window without querying the OS.

        Used after an explicit activation (cycle_next etc.) where the OS
        foreground-window state may lag behind the actual activation call.
        No-ops if hwnd is not currently tracked.
        """
        if hwnd not in self._windows:
            return
        now = time.time()
        self._active_hwnd = hwnd
        for h, window in self._windows.items():
            last_focused = window.last_focused
            if h == hwnd:
                last_focused = now
            self._windows[h] = Window(
                hwnd=window.hwnd,
                title=window.title,
                platform=window.platform,
                is_active=(h == hwnd),
                last_focused=last_focused,
            )
        logger.debug(
            "set_active_hwnd: hwnd=%d title=%r",
            hwnd,
            self._windows[hwnd].title,
        )

    def _update_active_window(self) -> None:
        """Sync is_active flags with the current OS foreground window."""
        try:
            active_hwnd = win32gui.GetForegroundWindow()
            if active_hwnd == 0:
                # GetForegroundWindow returns 0 during brief OS focus transitions.
                # Preserve whatever active state is currently tracked.
                return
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


# ---------------------------------------------------------------------------
# Process-tree based window discovery
# ---------------------------------------------------------------------------

_TH32CS_SNAPPROCESS = 0x00000002


class _PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.wintypes.DWORD),
        ("cntUsage", ctypes.wintypes.DWORD),
        ("th32ProcessID", ctypes.wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", ctypes.wintypes.DWORD),
        ("cntThreads", ctypes.wintypes.DWORD),
        ("th32ParentProcessID", ctypes.wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


def _get_child_process_ids(parent_pid: int) -> list[int]:
    """Return PIDs of all immediate child processes of parent_pid."""
    child_pids: list[int] = []
    snapshot = ctypes.windll.kernel32.CreateToolhelp32Snapshot(
        _TH32CS_SNAPPROCESS, 0
    )
    # INVALID_HANDLE_VALUE is 0xFFFFFFFF; as a signed HANDLE it comes back as -1
    if snapshot == ctypes.c_void_p(-1).value:
        logger.error("CreateToolhelp32Snapshot failed (INVALID_HANDLE_VALUE).")
        return child_pids

    entry = _PROCESSENTRY32()
    entry.dwSize = ctypes.sizeof(_PROCESSENTRY32)
    try:
        if ctypes.windll.kernel32.Process32First(snapshot, ctypes.byref(entry)):
            while True:
                if entry.th32ParentProcessID == parent_pid:
                    child_pids.append(entry.th32ProcessID)
                if not ctypes.windll.kernel32.Process32Next(
                    snapshot, ctypes.byref(entry)
                ):
                    break
    finally:
        ctypes.windll.kernel32.CloseHandle(snapshot)

    return child_pids


def list_windows_by_parent_process(parent_title_substring: str) -> list[Window]:
    """Enumerate table windows belonging to the same process as the platform launcher.

    Locates the launcher/lobby window(s) whose title contains
    parent_title_substring, then returns all other visible, non-minimised
    windows that share the same process OR belong to any of its child processes.
    The matched launcher window(s) themselves are excluded by HWND.

    This handles both architectures:
    - Single-process clients (e.g. GGPoker): tables live in the same process as
      the lobby; child-process enumeration yields nothing, but same-PID sibling
      windows are returned after excluding the lobby HWND.
    - Multi-process clients: child-process windows are included in addition to
      any same-PID siblings.

    Args:
        parent_title_substring: Case-insensitive substring identifying the
            platform's launcher / lobby window.

    Returns:
        list[Window]: Discovered table windows.
    """
    # Map launcher hwnd -> pid for every window matching the title pattern.
    launcher_hwnds: set[int] = set()
    launcher_pids: set[int] = set()

    def _find_launcher(hwnd: int, _: Any) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if parent_title_substring.lower() in title.lower():
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                launcher_hwnds.add(hwnd)
                launcher_pids.add(pid)
            except Exception as exc:
                logger.warning(
                    "GetWindowThreadProcessId failed for hwnd=%d: %s", hwnd, exc
                )

    try:
        win32gui.EnumWindows(_find_launcher, None)
    except Exception as exc:
        logger.error(
            "EnumWindows failed while searching for launcher %r: %s",
            parent_title_substring,
            exc,
        )
        return []

    if not launcher_pids:
        logger.debug(
            "No launcher window found for pattern %r.", parent_title_substring
        )
        return []

    # Allowed PIDs = launcher PIDs themselves + any child PIDs.
    allowed_pids: set[int] = set(launcher_pids)
    for ppid in launcher_pids:
        allowed_pids.update(_get_child_process_ids(ppid))

    windows: list[Window] = []

    def _collect_windows(hwnd: int, _: Any) -> None:
        if hwnd in launcher_hwnds:
            return  # exclude the launcher window(s) themselves
        if not win32gui.IsWindowVisible(hwnd):
            return
        if win32gui.IsIconic(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if not title:
            return
        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        if ex_style & win32con.WS_EX_TOOLWINDOW:
            return
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            return
        if pid in allowed_pids:
            windows.append(Window(hwnd=hwnd, title=title))

    try:
        win32gui.EnumWindows(_collect_windows, None)
    except Exception as exc:
        logger.error(
            "EnumWindows failed while collecting windows (pattern=%r): %s",
            parent_title_substring,
            exc,
        )
        return []

    logger.debug(
        "Discovered %d windows for launcher pattern %r (launcher_pids=%s).",
        len(windows),
        parent_title_substring,
        launcher_pids,
    )
    return windows
