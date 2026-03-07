"""Local window operations."""

import ctypes
import logging
import math
import time
from typing import Callable

import win32api
import win32con
import win32gui
import win32process

from src.windows.manager import MonitorInfo, Window, WindowManager, list_windows

logger = logging.getLogger(__name__)

_original_placements: dict[int, tuple[int, int, int, int]] = {}
_tiled_placements: dict[int, tuple[int, int, int, int]] = {}
_first_seen_aspect_ratios: dict[int, float] = {}


def _apply_window_pos_with_retry(
    hwnd: int,
    x: int,
    y: int,
    w: int,
    h: int,
    bounds: tuple[int, int, int, int] | None = None,
) -> None:
    """Apply a placement and retry once if OS/app snapping adjusts it."""
    u_flags = win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE
    win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, x, y, w, h, u_flags)

    current = _get_window_rect(hwnd)
    if current is None:
        return

    target = (x, y, w, h)
    tolerance = 2
    if all(abs(c - t) <= tolerance for c, t in zip(current, target)):
        return

    logger.debug(
        "Placement drift detected hwnd=%s current=%s target=%s; retrying",
        hwnd,
        current,
        target,
    )
    time.sleep(0.01)
    win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, x, y, w, h, u_flags)

    if bounds is None:
        return

    current = _get_window_rect(hwnd)
    if current is None:
        return

    cur_x, cur_y, cur_w, cur_h = current
    b_left, b_top, b_right, b_bottom = bounds
    b_w = max(1, b_right - b_left)
    b_h = max(1, b_bottom - b_top)

    # Keep full window in-bounds when possible. If the window's minimum size
    # exceeds available bounds, anchor it to top-left so maximum area remains visible.
    if cur_w >= b_w:
        target_x = b_left
    else:
        target_x = max(b_left, min(cur_x, b_right - cur_w))

    if cur_h >= b_h:
        target_y = b_top
    else:
        target_y = max(b_top, min(cur_y, b_bottom - cur_h))

    if target_x != cur_x or target_y != cur_y:
        logger.debug(
            "Clamping overflow hwnd=%s from=(%d,%d,%d,%d) to=(%d,%d,%d,%d) bounds=%s",
            hwnd,
            cur_x,
            cur_y,
            cur_w,
            cur_h,
            target_x,
            target_y,
            cur_w,
            cur_h,
            bounds,
        )
        win32gui.SetWindowPos(
            hwnd,
            win32con.HWND_TOP,
            target_x,
            target_y,
            cur_w,
            cur_h,
            u_flags,
        )


def _apply_tile_gap(
    placements: dict[int, tuple[int, int, int, int]],
    gap_px: int,
) -> dict[int, tuple[int, int, int, int]]:
    """Apply vertical spacing while keeping columns edge-to-edge.

    This keeps the left edge anchored and avoids horizontal seams between
    columns. ``gap_px`` is treated as vertical row spacing.
    """
    if gap_px <= 0 or len(placements) <= 1:
        return placements

    inset_t = gap_px // 2
    inset_b = gap_px - inset_t

    gapped: dict[int, tuple[int, int, int, int]] = {}
    for hwnd, (x, y, w, h) in placements.items():
        new_x = x
        new_y = y + inset_t
        new_w = max(1, w)
        new_h = max(1, h - (inset_t + inset_b))
        gapped[hwnd] = (new_x, new_y, new_w, new_h)

    return gapped


def _fit_placements_to_aspect_ratios(
    placements: dict[int, tuple[int, int, int, int]],
    aspect_ratios: dict[int, float],
) -> dict[int, tuple[int, int, int, int]]:
    """Fit window rects into slots while preserving per-window aspect ratio."""
    fitted: dict[int, tuple[int, int, int, int]] = {}
    for hwnd, (x, y, w, h) in placements.items():
        aspect = aspect_ratios.get(hwnd)
        if aspect is None or aspect <= 0 or w <= 0 or h <= 0:
            fitted[hwnd] = (x, y, max(1, w), max(1, h))
            continue

        slot_aspect = (w / h) if h > 0 else aspect
        if slot_aspect > aspect:
            # Slot is wider than target aspect: limit by height.
            fit_h = h
            fit_w = max(1, int(round(fit_h * aspect)))
        else:
            # Slot is taller than target aspect: limit by width.
            fit_w = w
            fit_h = max(1, int(round(fit_w / aspect)))

        fit_w = min(w, fit_w)
        fit_h = min(h, fit_h)
        fit_x = x
        fit_y = y
        fitted[hwnd] = (fit_x, fit_y, fit_w, fit_h)

    return fitted


def _compact_rows_horizontally(
    placements: dict[int, tuple[int, int, int, int]],
    exclude_hwnds: set[int] | None = None,
) -> dict[int, tuple[int, int, int, int]]:
    """Pack windows left-to-right per row to remove inter-column gaps."""
    exclude = exclude_hwnds or set()
    compacted = dict(placements)

    rows: dict[int, list[tuple[int, int, int, int, int]]] = {}
    for hwnd, (x, y, w, h) in placements.items():
        if hwnd in exclude:
            continue
        rows.setdefault(y, []).append((hwnd, x, y, w, h))

    for _, row_windows in rows.items():
        ordered = sorted(row_windows, key=lambda item: item[1])
        if not ordered:
            continue

        cursor_x = ordered[0][1]
        for hwnd, _, y, w, h in ordered:
            compacted[hwnd] = (cursor_x, y, w, h)
            cursor_x += w

    return compacted


def _row_groups_from_placements(
    placements: dict[int, tuple[int, int, int, int]],
    exclude_hwnds: set[int] | None = None,
) -> list[list[int]]:
    """Build per-row window order from planned placements."""
    exclude = exclude_hwnds or set()
    rows: dict[int, list[tuple[int, int]]] = {}

    for hwnd, (x, y, _w, _h) in placements.items():
        if hwnd in exclude:
            continue
        rows.setdefault(y, []).append((x, hwnd))

    grouped: list[list[int]] = []
    for row_y in sorted(rows.keys()):
        ordered = sorted(rows[row_y], key=lambda item: item[0])
        if len(ordered) >= 2:
            grouped.append([hwnd for _x, hwnd in ordered])

    return grouped


def _pack_rows_left_with_actual_rects(
    row_groups: list[list[int]],
    bounds: tuple[int, int, int, int],
) -> None:
    """Close horizontal gaps row-by-row using actual post-snap rects.

    This avoids introducing overlap from planned widths that may differ from
    final OS-enforced sizes.
    """
    for row in row_groups:
        prev_right: int | None = None

        for hwnd in row:
            if not win32gui.IsWindow(hwnd):
                continue

            current = _get_window_rect(hwnd)
            if current is None:
                continue
            cur_x, cur_y, cur_w, cur_h = current

            if prev_right is None:
                prev_right = cur_x + cur_w
                continue

            gap = cur_x - prev_right
            if gap != 0:
                new_x = prev_right
                _apply_window_pos_with_retry(
                    hwnd,
                    new_x,
                    cur_y,
                    cur_w,
                    cur_h,
                    bounds=bounds,
                )
                updated = _get_window_rect(hwnd)
                if updated is not None:
                    cur_x, cur_y, cur_w, cur_h = updated

            prev_right = cur_x + cur_w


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


def _compute_master_stack_placements(
    *,
    left: int,
    top: int,
    width: int,
    height: int,
    hwnds: list[int],
    master_hwnd: int | None,
    master_ratio: float,
    master_side: str,
) -> dict[int, tuple[int, int, int, int]]:
    """Compute placements for master-stack mode.

    One master window gets the configured ratio of the target area. Remaining
    windows are arranged in a vertical stack in the non-master region.
    """
    if not hwnds:
        return {}

    if len(hwnds) == 1:
        return {hwnds[0]: (left, top, width, height)}

    ordered = list(hwnds)
    if master_hwnd is not None and master_hwnd in ordered:
        ordered.remove(master_hwnd)
        ordered.insert(0, master_hwnd)

    master = ordered[0]
    stack = ordered[1:]

    master_w = int(round(width * master_ratio))
    master_w = max(1, min(width - 1, master_w))
    stack_w = width - master_w

    placements: dict[int, tuple[int, int, int, int]] = {}
    if master_side == "right":
        placements[master] = (left + stack_w, top, master_w, height)
        stack_left = left
    else:
        placements[master] = (left, top, master_w, height)
        stack_left = left + master_w

    stack_count = len(stack)
    if stack_count <= 3:
        # Small stacks stay in a classic vertical strip.
        base_h = height // stack_count
        remainder = height % stack_count
        cur_y = top
        for idx, hwnd in enumerate(stack):
            h = base_h + (1 if idx < remainder else 0)
            placements[hwnd] = (stack_left, cur_y, stack_w, h)
            cur_y += h
    else:
        # Larger stacks are spread across a grid so windows do not collapse
        # into tiny heights that can trigger app-side snap/min-size overlap.
        min_cell_h = 220
        min_cell_w = 420 if stack_count > 6 else 320
        max_rows_by_h = max(1, height // min_cell_h)
        max_cols_by_w = max(1, stack_w // min_cell_w)

        rows = min(stack_count, max_rows_by_h)
        cols = int(math.ceil(stack_count / rows))
        if cols > max_cols_by_w:
            cols = max_cols_by_w
            rows = int(math.ceil(stack_count / cols))
        rows = min(rows, max(1, height))
        cols = int(math.ceil(stack_count / rows))

        col_w = [stack_w // cols] * cols
        for i in range(stack_w % cols):
            col_w[i] += 1

        row_h = [height // rows] * rows
        for i in range(height % rows):
            row_h[i] += 1

        col_x: list[int] = []
        x = stack_left
        for w in col_w:
            col_x.append(x)
            x += w

        row_y: list[int] = []
        y = top
        for h in row_h:
            row_y.append(y)
            y += h

        for idx, hwnd in enumerate(stack):
            r = idx // cols
            c = idx % cols
            placements[hwnd] = (col_x[c], row_y[r], col_w[c], row_h[r])

    return placements


def tile_windows(
    monitors: list[MonitorInfo],
    hwnds: list[int],
    mode: str = "grid",
    master_hwnd: int | None = None,
    master_ratio: float = 0.60,
    master_side: str = "left",
    tile_gap_px: int = 4,
    preserve_aspect_ratio_grid: bool = False,
    toggle: bool = True,
) -> None:
    """Toggles window positions between a grid layout and their original spots."""

    if toggle and _is_tiled(hwnds):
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
    aspect_ratios: dict[int, float] = {}
    for hwnd in hwnds:
        rect = _get_window_rect(hwnd)
        if rect:
            _original_placements[hwnd] = rect
            _, _, rw, rh = rect
            if rh > 0:
                if hwnd not in _first_seen_aspect_ratios:
                    _first_seen_aspect_ratios[hwnd] = rw / rh
                aspect_ratios[hwnd] = _first_seen_aspect_ratios[hwnd]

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
    placements: dict[int, tuple[int, int, int, int]] = {}

    if mode == "vertical":
        cell_h = monitor_h // count
        for i, hwnd in enumerate(hwnds):
            x = left
            y = top + i * cell_h
            w = monitor_w
            h = cell_h if i < count - 1 else bottom - y
            placements[hwnd] = (x, y, w, h)

    elif mode == "horizontal":
        cell_w = monitor_w // count
        for i, hwnd in enumerate(hwnds):
            x = left + i * cell_w
            y = top
            w = cell_w if i < count - 1 else right - x
            h = monitor_h
            placements[hwnd] = (x, y, w, h)

    elif mode == "master-stack":
        placements = _compute_master_stack_placements(
            left=left,
            top=top,
            width=monitor_w,
            height=monitor_h,
            hwnds=hwnds,
            master_hwnd=master_hwnd,
            master_ratio=master_ratio,
            master_side=master_side,
        )

    else:  # grid
        if count == 1:
            # Single window: keep original size, snap to top-left of work area.
            hwnd = hwnds[0]
            orig = _original_placements.get(hwnd)
            if orig:
                orig_w, orig_h = orig[2], orig[3]
            else:
                curr = _get_window_rect(hwnd)
                orig_w, orig_h = (curr[2], curr[3]) if curr else (monitor_w, monitor_h)
            placements = {hwnd: (left, top, orig_w, orig_h)}
        else:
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
            fallback_row_h = max(1, monitor_h // rows)
            row_heights = [h if h > 0 else fallback_row_h for h in row_heights]
            total_h = sum(row_heights)
            scale = monitor_h / total_h if total_h > 0 else 1.0

            placements = {}
            current_y = top
            for r in range(rows):
                if r == rows - 1:
                    scaled_h = bottom - current_y
                else:
                    scaled_h = max(1, int(row_heights[r] * scale))
                for c in range(cols):
                    i = r * cols + c
                    if i >= count:
                        break

                    hwnd = hwnds[i]
                    x = left + c * cell_w
                    placements[hwnd] = (x, current_y, cell_w, scaled_h)
                current_y += scaled_h

    placements = _apply_tile_gap(placements, tile_gap_px)
    row_groups_for_repack: list[list[int]] = []

    if mode == "master-stack":
        placements = _fit_placements_to_aspect_ratios(placements, aspect_ratios)
        effective_master = master_hwnd
        if effective_master not in placements and placements:
            effective_master = max(
                placements,
                key=lambda hwnd: placements[hwnd][2] * placements[hwnd][3],
            )
        excluded = {effective_master} if effective_master in placements else set()
        placements = _compact_rows_horizontally(placements, exclude_hwnds=excluded)
        row_groups_for_repack = _row_groups_from_placements(
            placements,
            exclude_hwnds=excluded,
        )
    elif mode == "grid" and preserve_aspect_ratio_grid:
        placements = _fit_placements_to_aspect_ratios(placements, aspect_ratios)
        placements = _compact_rows_horizontally(placements)
        row_groups_for_repack = _row_groups_from_placements(placements)

    for hwnd, (x, y, w, h) in placements.items():
        if win32gui.IsWindow(hwnd):
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.05)
            _apply_window_pos_with_retry(hwnd, x, y, w, h, bounds=combined_rect)

    if row_groups_for_repack:
        _pack_rows_left_with_actual_rects(row_groups_for_repack, combined_rect)

    _tiled_placements.clear()
    for hwnd, planned in placements.items():
        if win32gui.IsWindow(hwnd):
            actual = _get_window_rect(hwnd)
            if actual is not None:
                _tiled_placements[hwnd] = actual
                continue
        _tiled_placements[hwnd] = planned

    logger.info("Tiling complete. Press hotkey again to revert.")


def sort_windows(
    manager: WindowManager,
    title_filter: str,
    key: Callable[[Window], object] | None = None,
) -> list[Window]:
    """Refresh the window list and reorder it by screen position.

    Calls update_windows first so the manager always operates on the current
    set of open windows (satisfies M3-T2).

    Args:
        manager: The shared WindowManager instance.
        title_filter: Platform window-title substring used to enumerate windows.
        key: Optional sort key callable.  When None the default order is
             top-to-bottom then left-to-right (primary: top edge, secondary:
             left edge) using win32gui.GetWindowRect.

    Returns:
        The sorted list of Window objects, now reflected in the manager.
    """
    # M3-T2 — refresh before sorting
    fresh_windows = list_windows(title_substring=title_filter)
    manager.update_windows(fresh_windows)
    logger.debug(
        "sort_windows: refreshed %d windows for filter %r.",
        len(fresh_windows),
        title_filter,
    )

    windows = manager.get_all_windows()
    if not windows:
        logger.info("sort_windows: no windows to sort.")
        return []

    if key is None:

        def _position_key(window: Window) -> tuple[int, int]:
            try:
                rect = win32gui.GetWindowRect(window.hwnd)
                # rect = (left, top, right, bottom)
                return (rect[1], rect[0])  # (top, left)
            except Exception:
                return (0, 0)

        key = _position_key

    sorted_windows = sorted(windows, key=key)
    manager.set_windows_order(sorted_windows)
    logger.debug(
        "sort_windows: ordered %d windows top-to-bottom/left-to-right.",
        len(sorted_windows),
    )
    return sorted_windows


def _activate_window(hwnd: int) -> bool:
    """Bring *hwnd* to the foreground by clicking its center, then restore the mouse.

    Saves the current cursor position, moves to the window center, sends a
    left-click to make the window fully functional, then restores the cursor to
    its original position.  Restores the window first if it is minimized.

    Windows restricts SetForegroundWindow to the current foreground process.
    We work around this by temporarily attaching our thread's input queue to
    the shell (Explorer) thread, which is always considered foreground, before
    making the call.  Returns True on success.
    """
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        # --- foreground-lock workaround --------------------------------------
        shell_hwnd = win32gui.FindWindow("Shell_TrayWnd", None)
        cur_tid = win32api.GetCurrentThreadId()
        shell_tid = (
            win32process.GetWindowThreadProcessId(shell_hwnd)[0] if shell_hwnd else None
        )
        if shell_tid and shell_tid != cur_tid:
            ctypes.windll.user32.AttachThreadInput(shell_tid, cur_tid, True)
        try:
            win32gui.SetForegroundWindow(hwnd)
        finally:
            if shell_tid and shell_tid != cur_tid:
                ctypes.windll.user32.AttachThreadInput(shell_tid, cur_tid, False)
        # ---------------------------------------------------------------------

        # Save cursor position, click the window center, then restore.
        original_pos = win32api.GetCursorPos()
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        cx = (left + right) // 2
        cy = (top + bottom) // 2
        win32api.SetCursorPos((cx, cy))
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, cx, cy, 0, 0)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, cx, cy, 0, 0)
        win32api.SetCursorPos(original_pos)

        return True
    except Exception as exc:
        logger.error("Failed to activate hwnd=%d: %s", hwnd, exc)
        return False


def cycle_next(manager: WindowManager) -> int | None:
    """Bring the next tracked window to the foreground.

    Cycles forward through the manager's current window list.  If no window
    is currently active, activates the first one.  The caller is responsible
    for calling manager.update_windows() with a fresh list before this.

    Returns the hwnd of the activated window, or None on failure.
    """
    windows = manager.get_windows_in_cycle_order()
    if not windows:
        logger.warning("cycle_next: no tracked windows.")
        return None

    active = manager.get_active_window()
    if active is None:
        target = windows[0]
    else:
        idx = next((i for i, w in enumerate(windows) if w.hwnd == active.hwnd), -1)
        target = windows[(idx + 1) % len(windows)]

    if _activate_window(target.hwnd):
        manager.set_active_hwnd(target.hwnd)
        logger.info("cycle_next: activated '%s' (hwnd=%d).", target.title, target.hwnd)
        return target.hwnd
    return None


def cycle_prev(manager: WindowManager) -> int | None:
    """Bring the previous tracked window to the foreground.

    Cycles backward through the manager's current window list.  If no window
    is currently active, activates the last one.  The caller is responsible
    for calling manager.update_windows() with a fresh list before this.

    Returns the hwnd of the activated window, or None on failure.
    """
    windows = manager.get_windows_in_cycle_order()
    if not windows:
        logger.warning("cycle_prev: no tracked windows.")
        return None

    active = manager.get_active_window()
    if active is None:
        target = windows[-1]
    else:
        idx = next((i for i, w in enumerate(windows) if w.hwnd == active.hwnd), 0)
        target = windows[(idx - 1) % len(windows)]

    if _activate_window(target.hwnd):
        manager.set_active_hwnd(target.hwnd)
        logger.info("cycle_prev: activated '%s' (hwnd=%d).", target.title, target.hwnd)
        return target.hwnd
    return None


def activate_window_at_index(manager: WindowManager, index: int) -> int | None:
    """Bring the window at the given cycle-order index to the foreground.

    index is 0-based. Returns the hwnd on success, None if the index is out
    of range or activation fails. The caller is responsible for calling
    manager.update_windows() with a fresh list before this.
    """
    windows = manager.get_windows_in_cycle_order()
    if not windows:
        logger.warning("activate_window_at_index: no tracked windows.")
        return None
    if index < 0 or index >= len(windows):
        logger.warning(
            "activate_window_at_index: index %d out of range (0-%d).",
            index,
            len(windows) - 1,
        )
        return None
    target = windows[index]
    if _activate_window(target.hwnd):
        manager.set_active_hwnd(target.hwnd)
        logger.info(
            "activate_window_at_index: activated '%s' (hwnd=%d) at index %d.",
            target.title,
            target.hwnd,
            index,
        )
        return target.hwnd
    return None
