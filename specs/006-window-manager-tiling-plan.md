# Implementation Plan for Spec 006: Window Manager Tiling

## 1) Summary

Build a manual window tiling feature for the pokerlord application. The user selects a target monitor and one or more visible windows, then triggers a tile operation that arranges the windows in a flush grid layout across the monitor's work area. The system uses Win32 APIs (`EnumDisplayMonitors`, `GetMonitorInfo`, `EnumWindows`, `SetWindowPos`) via `pywin32`, which is already a project dependency. Grid orientation prefers more columns than rows. Minimized windows are excluded from the selection list. No gaps between windows. No automatic re-tiling. The operation must complete within 500 ms for 20 windows and handle mixed-DPI monitors.

## 2) Milestones

### Milestone 1: Monitor Enumeration

- **Goal:** The system can discover all connected monitors and expose their index, identifier, and work area.
- **Exit criteria:** Calling the monitor enumeration function returns a list of monitor info objects with correct work area bounds, verified by log output on a multi-monitor machine.
- **Dependencies:** None.

### Milestone 2: Window Discovery

- **Goal:** The system can enumerate all visible, non-minimized windows and expose them for selection.
- **Exit criteria:** Calling the window discovery function returns a list of selectable windows with title and handle, excluding minimized/hidden windows, verified by log output.
- **Dependencies:** None.

### Milestone 3: Grid Calculation

- **Goal:** Given a window count and a work area rectangle, the system computes grid cell positions (rows, columns, x/y/w/h per cell) with no overlap and no gaps.
- **Exit criteria:** For N windows, the function returns N non-overlapping rectangles that tile the work area, preferring more columns. Single-window case returns the full work area.
- **Dependencies:** None.

### Milestone 4: Window Tiling Operation

- **Goal:** The system repositions and resizes selected windows into the computed grid cells on the target monitor.
- **Exit criteria:** Triggering the tile operation moves the selected windows into the grid on the chosen monitor. Z-order is preserved. The operation is DPI-aware.
- **Dependencies:** M1, M2, M3.

### Milestone 5: Manual Trigger Integration

- **Goal:** The user can trigger the tiling operation through the application (e.g., tray menu or debug input).
- **Exit criteria:** A user-accessible trigger (tray menu item or command) invokes the full tiling pipeline: pick monitor, pick windows, tile.
- **Dependencies:** M4.

## 3) Task List

### M1-T1: Implement monitor enumeration

- **Description:** Implement monitor enumeration using `EnumDisplayMonitors` and `GetMonitorInfo`. Return a list of dataclass/dict objects containing: index, device name, full bounds, work area bounds.
- **Inputs / Outputs:** Input: None. Output: `list[MonitorInfo]`.
- **Files expected to change:** `src/windows/manager.py`
- **Done criteria:** Function returns correct monitor list with work areas on a multi-monitor setup; log output confirms.
- **Risks / Notes:** DPI-aware bounds require `SetProcessDPIAware` or manifest; must call early in startup.

### M1-T2: Ensure DPI awareness at startup

- **Description:** Ensure DPI awareness is set at application startup before any monitor/window API calls.
- **Inputs / Outputs:** Input: None. Output: Process marked DPI-aware.
- **Files expected to change:** `src/main.py`
- **Done criteria:** `ctypes.windll.shcore.SetProcessDpiAwareness(2)` (or equivalent) is called before `QApplication` init.
- **Risks / Notes:** Must be called once, before any Win32 or Qt window calls. PyQt6 may handle this partially.

### M2-T1: Implement window enumeration

- **Description:** Implement window enumeration using `EnumWindows`. Filter to visible, non-minimized, titled windows. Return list of objects with: hwnd, title.
- **Inputs / Outputs:** Input: None. Output: `list[WindowInfo]`.
- **Files expected to change:** `src/windows/manager.py`
- **Done criteria:** Function returns only visible, non-minimized windows with non-empty titles. Minimized windows are excluded entirely.
- **Risks / Notes:** Some system/invisible windows have titles; may need to filter by `WS_EX_TOOLWINDOW` or exclude zero-area windows.

### M3-T1: Implement grid dimension calculation

- **Description:** Given N windows, compute `(cols, rows)` where `cols >= rows` (prefer more columns). Handle N=0 (return empty) and N=1 (single cell = full area).
- **Inputs / Outputs:** Input: `count: int`. Output: `(cols, rows)`.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** `cols = ceil(sqrt(N))`, `rows = ceil(N / cols)`. For N=0 returns `(0, 0)`. For N=1 returns `(1, 1)`.
- **Risks / Notes:** Straightforward math.

### M3-T2: Implement cell rectangle computation

- **Description:** Given work area `(x, y, w, h)` and `(cols, rows)` and N windows, produce N non-overlapping rectangles that cover the work area flush (no gaps). Last row may have fewer cells that stretch wider.
- **Inputs / Outputs:** Input: work area rect, cols, rows, N. Output: `list[Rect]`.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** All N rects are non-overlapping, union covers full work area, no gaps larger than 0 px between adjacent cells.
- **Risks / Notes:** Integer rounding: distribute remainder pixels across cells to avoid 1-px gaps.

### M4-T1: Implement the tile operation

- **Description:** Accept a target monitor and a list of window handles. Compute grid, then call `SetWindowPos` for each window to move/resize it into its cell. Use `SWP_NOZORDER` to preserve z-order. Use `BeginDeferWindowPos` / `DeferWindowPos` / `EndDeferWindowPos` to batch moves and reduce flicker.
- **Inputs / Outputs:** Input: `MonitorInfo`, `list[hwnd]`. Output: windows repositioned.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** Windows appear in the correct grid positions on the target monitor. No overlap with taskbar. Z-order unchanged.
- **Risks / Notes:** `DeferWindowPos` batching is the key to meeting the 500 ms target and avoiding flicker. If a window is hung, `DeferWindowPos` may stall -- consider `SWP_ASYNCWINDOWPOS`.

### M4-T2: Handle tiling edge cases

- **Description:** Handle edge cases in the tile operation: zero windows selected (log/display informational message, no action), one window selected (maximize to work area).
- **Inputs / Outputs:** Input: same as M4-T1. Output: message or single-window maximize.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** Zero-selection produces a message and no window moves. Single-selection maximizes the window to the work area rect (not Win32 maximize, but `SetWindowPos` to fill work area).
- **Risks / Notes:** Spec says "maximize within the work area" -- use `SetWindowPos` to fill the rect, not `ShowWindow(SW_MAXIMIZE)`, to avoid the window being in "maximized state" which changes resize behavior.

### M5-T1: Add tray menu entry

- **Description:** Add a "Tile Windows" entry to the system tray context menu. When clicked, trigger the tiling pipeline.
- **Inputs / Outputs:** Input: user click. Output: tiling flow starts.
- **Files expected to change:** `src/gui/tray.py`
- **Done criteria:** Tray menu contains a "Tile Windows" item. Clicking it invokes the tiling pipeline.
- **Risks / Notes:** Need to decide how monitor and window selection happens from a tray menu -- likely a submenu per monitor, then a window picker dialog.

### M5-T2: Implement monitor selection UI

- **Description:** When the user triggers tiling, present a submenu or dialog listing available monitors by index and name. User picks one.
- **Inputs / Outputs:** Input: list of monitors. Output: selected `MonitorInfo`.
- **Files expected to change:** `src/gui/tray.py` or new file in `src/gui/`
- **Done criteria:** User can see and select from available monitors.
- **Risks / Notes:** A tray submenu (one item per monitor) is the lightest approach.

### M5-T3: Implement window selection UI

- **Description:** After monitor is chosen, present a dialog listing visible windows (title + handle). User selects one or more and confirms.
- **Inputs / Outputs:** Input: list of `WindowInfo`. Output: selected `list[hwnd]`.
- **Files expected to change:** New file in `src/gui/` (e.g., `src/gui/widgets/window_picker.py`)
- **Done criteria:** User sees a checklist of visible windows, can select multiple, and confirm. Only non-minimized windows appear.
- **Risks / Notes:** A simple `QDialog` with `QListWidget` + checkboxes. Keep it minimal per spec scope.

### M5-T4: Wire the full pipeline

- **Description:** Wire the full pipeline: tray trigger -> monitor selection -> window selection -> tile operation. Integrate into `main.py` bootstrap so the windows module is initialized at startup.
- **Inputs / Outputs:** Input: all prior components. Output: end-to-end flow works.
- **Files expected to change:** `src/main.py`, `src/gui/tray.py`
- **Done criteria:** Clicking "Tile Windows" -> picking a monitor -> picking windows -> windows tile correctly.
- **Risks / Notes:** Ensure the operation runs on the main thread (Win32 calls must happen on the thread that owns the windows, or use `SWP_ASYNCWINDOWPOS`).

## 4) Edge Cases & Failure Modes

| Edge Case | Spec Requirement | Where Handled |
|-----------|-----------------|---------------|
| Zero windows selected | MUST display informational message, no tiling action | M4-T2 in `operations.py` |
| One window selected | MUST maximize to work area (not Win32 maximize) | M4-T2 in `operations.py` |
| Monitor disconnected between enumeration and tiling | Not specified -- defensive check | M4-T1: re-validate monitor before tiling; abort with message if invalid |
| Window closed between selection and tiling | Not specified -- defensive check | M4-T1: skip invalid hwnds, tile remaining |
| Non-square window count (e.g., 5) | Grid prefers more columns (3x2 for 5) | M3-T1: `cols = ceil(sqrt(N))` |
| Mixed DPI monitors | MUST support different DPI scaling | M1-T2: process-level DPI awareness set at startup |
| Integer rounding in cell sizes | No more than 1 px gap (spec allows up to 1 px) | M3-T2: distribute remainder pixels |
| Hung/unresponsive window in selection | Could stall `SetWindowPos` | M4-T1: use `SWP_ASYNCWINDOWPOS` flag |
| Minimized windows in enumeration | Exclude entirely from selection list | M2-T1: filter by `IsIconic` |

## 5) Validation Checks (No Tests)

1. **Monitor enumeration log check:** After M1-T1, run the app and verify log output lists all connected monitors with correct work area bounds. Compare against Windows Display Settings.

2. **Window enumeration log check:** After M2-T1, run the app and verify log output lists open windows. Confirm minimized windows are absent. Open/minimize a window and re-run to verify filtering.

3. **Grid math spot check:** After M3-T2, add temporary log output for grid cell rects. Verify manually:
   - 4 windows = 2x2 grid, cells cover full work area.
   - 5 windows = 3x2 grid (3 top, 2 bottom stretched wider).
   - 1 window = single cell = full work area.
   - 0 windows = empty list.

4. **Single-window tiling:** After M4-T2, select one window and tile. Verify it fills the monitor work area exactly (not overlapping taskbar).

5. **Multi-window tiling visual check:** After M4-T1, select 4+ windows and tile to a monitor. Visually confirm:
   - Windows are flush with no visible gaps.
   - No window overlaps the taskbar.
   - Z-order is unchanged (window that was on top is still on top).

6. **Different monitor tiling:** Tile to monitor 1, then to monitor 3. Verify windows land on the correct monitor each time.

7. **DPI check:** If monitors have different DPI scaling, tile to each and verify windows are correctly sized (not half-size or double-size).

8. **Performance spot check:** Select 15-20 windows and tile. Verify the operation feels instantaneous (well under 500 ms). Optionally add a timing log.

9. **Zero-selection message:** Trigger tile with no windows selected. Verify an informational message appears and no windows move.

10. **No auto-retile verification:** After tiling, manually resize or close a tiled window. Verify the remaining windows do not re-arrange.
