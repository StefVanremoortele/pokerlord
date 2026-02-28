"""Local window operations."""

import logging
import math
import time
import win32con
import win32gui

from src.windows.manager import MonitorInfo

logger = logging.getLogger(__name__)

_original_placements: dict[int, tuple[int, int, int, int]] = {}
_tiled_placements: dict[int, tuple[int, int, int, int]] = {}


def _get_window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    """Gets the current screen coordinates and size of a window."""
    try:
        rect = win32gui.GetWindowRect(hwnd)
        return (rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1])
    except Exception as e:
        logger.error(f"Could not get rect for window {hwnd}: {e}")
    return None


def _is_tiled(hwnds: list[int]) -> bool:
    """Check if more than half of the windows are in their tiled positions."""
    if not _tiled_placements:
        return False

    tiled_count = 0
    # Use a tolerance for position checks to account for rounding
    tolerance = 2
    for hwnd in hwnds:
        current_rect = _get_window_rect(hwnd)
        if current_rect and hwnd in _tiled_placements:
            tiled_rect = _tiled_placements[hwnd]
            if all(abs(c - t) <= tolerance for c, t in zip(current_rect, tiled_rect)):
                tiled_count += 1

    return tiled_count > len(hwnds) / 2


def tile_windows(monitor: MonitorInfo, hwnds: list[int]) -> None:
    """Toggles window positions between a grid layout and their original spots."""

    if _is_tiled(hwnds):
        logger.info("Reverting windows to original positions.")
        for hwnd, rect in _original_placements.items():
            if win32gui.IsWindow(hwnd):
                x, y, w, h = rect
                win32gui.SetWindowPos(
                    hwnd, win32con.HWND_TOP, x, y, w, h, win32con.SWP_NOZORDER
                )
        _original_placements.clear()
        _tiled_placements.clear()
        return

    count = len(hwnds)
    if count == 0:
        return

    logger.debug(f"Tiling {count} windows on {monitor.device_name}.")

    _original_placements.clear()
    for hwnd in hwnds:
        rect = _get_window_rect(hwnd)
        if rect:
            _original_placements[hwnd] = rect

    cols = int(math.ceil(math.sqrt(count)))
    left, top, right, bottom = monitor.work_rect
    monitor_h = bottom - top
    cell_w = (right - left) // cols

    row_heights = [0] * (count // cols + 1)
    unscaled_placements = {}

    for i, hwnd in enumerate(hwnds):
        if hwnd not in _original_placements:
            continue
        row = i // cols
        original_w, original_h = _original_placements[hwnd][2:]
        aspect = original_w / original_h if original_h > 0 else 1.0
        new_w = cell_w
        new_h = int(new_w / aspect)
        row_heights[row] = max(row_heights[row], new_h)
        current_row_top = top + sum(row_heights[:row])
        unscaled_placements[hwnd] = (
            left + (i % cols) * cell_w,
            current_row_top,
            new_w,
            new_h,
        )

    total_h = sum(row_heights)
    scale = monitor_h / total_h if total_h > monitor_h else 1.0

    _tiled_placements.clear()
    u_flags = win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE
    for hwnd, (x, y, w, h) in unscaled_placements.items():
        scaled_x = int((x - left) * scale + left)
        scaled_y = int((y - top) * scale + top)
        scaled_w = int(w * scale)
        scaled_h = int(h * scale)

        _tiled_placements[hwnd] = (scaled_x, scaled_y, scaled_w, scaled_h)

        if win32gui.IsWindow(hwnd):
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.05)
            win32gui.SetWindowPos(
                hwnd, win32con.HWND_TOP, scaled_x, scaled_y, scaled_w, scaled_h, u_flags
            )

    logger.info("Tiling complete. Press hotkey again to revert.")
