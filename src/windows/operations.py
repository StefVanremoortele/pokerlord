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
            else:
                logger.debug(
                    f"HWND {hwnd} mismatch: Current={current_rect}, Tiled={tiled_rect}"
                )

    return tiled_count > len(hwnds) / 2


def tile_windows(
    monitors: list[MonitorInfo], hwnds: list[int], mode: str = "grid"
) -> None:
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

    _original_placements.clear()
    for hwnd in hwnds:
        rect = _get_window_rect(hwnd)
        if rect:
            _original_placements[hwnd] = rect

    if len(monitors) > 1:
        min_left = min(m.work_rect[0] for m in monitors)
        min_top = min(m.work_rect[1] for m in monitors)
        max_right = max(m.work_rect[2] for m in monitors)
        max_bottom = max(m.work_rect[3] for m in monitors)
        combined_rect = (min_left, min_top, max_right, max_bottom)
    else:
        combined_rect = monitors[0].work_rect

    left, top, right, bottom = combined_rect
    monitor_w = right - left
    monitor_h = bottom - top
    unscaled_placements = {}

    if mode == "vertical":
        cell_h = monitor_h // count
        for i, hwnd in enumerate(hwnds):
            x = left
            y = top + i * cell_h
            w = monitor_w
            h = cell_h
            unscaled_placements[hwnd] = (x, y, w, h)

    elif mode == "horizontal":
        cell_w = monitor_w // count
        for i, hwnd in enumerate(hwnds):
            x = left + i * cell_w
            y = top
            w = cell_w
            h = monitor_h
            unscaled_placements[hwnd] = (x, y, w, h)

    else:  # grid
        # Determine grid dimensions, preferring more rows for small counts
        if count <= 3:
            cols = count
        else:
            cols = int(math.ceil(math.sqrt(count)))

        if cols == 0:
            cols = 1
        rows = int(math.ceil(count / cols))
        cell_w = monitor_w // cols

        # Calculate row heights based on aspect ratio
        row_heights = [0] * rows
        for i, hwnd in enumerate(hwnds):
            if hwnd not in _original_placements:
                continue
            row = i // cols
            original_w, original_h = _original_placements[hwnd][2:]
            aspect = original_w / original_h if original_h > 0 else 1.0
            new_h = int(cell_w / aspect)
            row_heights[row] = max(row_heights[row], new_h)

        # Scale to fit monitor height
        total_h = sum(row_heights)
        scale = monitor_h / total_h if total_h > 0 else 1.0

        placements = {}
        current_y = top
        for r in range(rows):
            scaled_h = int(row_heights[r] * scale)
            for c in range(cols):
                i = r * cols + c
                if i >= count:
                    break

                hwnd = hwnds[i]
                x = left + c * cell_w
                placements[hwnd] = (x, current_y, cell_w, scaled_h)
            current_y += scaled_h

        _tiled_placements.clear()
        u_flags = win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE
        for hwnd, (x, y, w, h) in placements.items():
            _tiled_placements[hwnd] = (x, y, w, h)

            if win32gui.IsWindow(hwnd):
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                    time.sleep(0.05)
                win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, x, y, w, h, u_flags)

    logger.info("Tiling complete. Press hotkey again to revert.")
