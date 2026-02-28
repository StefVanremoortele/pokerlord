# Implementation Plan for Spec 006: Stateful Window Manager

## 1) Summary

Enhance the existing `WindowManager` with a fully stateful window list, correct active-window tracking, and a new `sort_windows` operation in `WindowOperations`. Wire keystroke dispatch to fall back to the active window when no explicit target is provided. The `Window` domain type and architecture docs already partially reflect this spec; the primary work is fixing a `WindowInfo` type inconsistency in the manager, implementing `sort_windows`, calling `update_windows` on every tiling or sorting command, and adding active-window-fallback routing to the keystroke dispatcher stub. No new GUI elements are introduced and the low-level keystroke send mechanism is not changed.

## 2) Milestones

### Milestone 1: WindowManager State is Correct and Accessible

- **Goal:** `WindowManager` maintains an accurate, up-to-date list of `Window` objects and can identify the active window.
- **Exit criteria:** `get_all_windows()` returns all tracked platform windows; `get_active_window()` returns the window with foreground focus or `None`; `WindowInfo` type inconsistency is resolved.
- **Dependencies:** None.

### Milestone 2: `sort_windows` Added to WindowOperations

- **Goal:** A `sort_windows` method exists on `WindowOperations` that reorders the `WindowManager`'s internal window list.
- **Exit criteria:** Calling `sort_windows` with a position-based key produces a deterministic, position-ordered list retrievable via `get_all_windows()`.
- **Dependencies:** M1.

### Milestone 3: Window List Refreshed on Tiling and Sorting Commands

- **Goal:** `WindowManager` state is always fresh before any tiling or sorting operation executes.
- **Exit criteria:** `TilingService` calls `update_windows` before tiling; `sort_windows` calls `update_windows` before sorting.
- **Dependencies:** M1, M2.

### Milestone 4: Keystroke Dispatch Routes to Active Window

- **Goal:** A `KeystrokeAction` with no explicit target is dispatched to the currently active window.
- **Exit criteria:** Dispatcher reads `get_active_window()` from `WindowManager` when `action.target` is absent; returns a failure `ExecutionResult` when no active window exists.
- **Dependencies:** M1.

### Milestone 5: Architecture Docs Updated

- **Goal:** `components.md` and `domain-model.md` reflect all new responsibilities.
- **Exit criteria:** `4.1 Window Manager` and `4.3 Window Operations` sections are updated; `Window` type entry is complete.
- **Dependencies:** M1–M4.

## 3) Task List

### M1-T1: Fix `WindowInfo` undefined type in `manager.py`

- **Description:** `list_windows()` and `update_windows()` reference `WindowInfo`, which is not defined in `manager.py`. Replace all references with the `Window` dataclass (already defined in the same file), or add a correct type alias if `list_windows` must return a lighter shape.
- **Inputs / Outputs:** Input: `src/windows/manager.py` as-is. Output: no `NameError` or `NameError`-equivalent at runtime; `update_windows` accepts `list[Window]`.
- **Files expected to change:** `src/windows/manager.py`
- **Done criteria:** `update_windows` and `list_windows` are internally type-consistent; the undefined name is eliminated.
- **Risks / Notes:** `list_windows` converts raw Win32 data into objects — confirm the conversion produces `Window` instances (with `hwnd`, `title`, `is_active=False`, `last_focused=0.0`) before the call to `update_windows`.

### M1-T2: Harden `_update_active_window` for untracked foreground windows

- **Description:** When `win32gui.GetForegroundWindow()` returns an hwnd not present in `_windows`, ensure `_active_hwnd` is set to `None` and all `is_active` flags are cleared. Currently this path may not be handled explicitly.
- **Inputs / Outputs:** Input: `_update_active_window()` logic. Output: exactly one `Window` has `is_active=True` after the call, or zero if the foreground window is not tracked.
- **Files expected to change:** `src/windows/manager.py`
- **Done criteria:** Calling `_update_active_window()` with a foreground hwnd outside `_windows` results in `get_active_window()` returning `None` and all windows having `is_active=False`.

### M2-T1: Add `sort_windows(manager, title_filter, key=None)` to `WindowOperations`

- **Description:** Implement a `sort_windows` function in `src/windows/operations.py` that accepts a `WindowManager` instance, a `title_filter` string (the platform window title substring), and an optional sort key callable. When `key` is `None`, the default sort order is **top-to-bottom, then left-to-right** using `win32gui.GetWindowRect` — primary key: `top`, secondary key: `left`. The function must reorder the manager's internal `_windows` dict by rebuilding it in sorted order (Python 3.7+ dict insertion order).
- **Inputs / Outputs:** Input: `WindowManager`, `title_filter: str`, `key: callable | None`. Output: manager's window list is reordered; sorted `list[Window]` returned.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** After `sort_windows`, `manager.get_all_windows()` returns windows ordered top-to-bottom then left-to-right by screen position when no key is provided.
- **Risks / Notes:** `_windows` is a private dict; `sort_windows` either writes directly or calls a new manager method. Prefer a manager method to avoid direct private access across modules.

### M2-T2: Add `set_windows_order(ordered)` to `WindowManager`

- **Description:** Add a method to `WindowManager` that accepts an ordered `list[Window]` and rebuilds `_windows` in that order, preserving all field values. This is the write-back mechanism used by `sort_windows`.
- **Inputs / Outputs:** Input: `list[Window]` in desired order. Output: `_windows` rebuilt; subsequent `get_all_windows()` returns them in that order.
- **Files expected to change:** `src/windows/manager.py`
- **Done criteria:** `get_all_windows()` reflects the new order after `set_windows_order` is called.

### M3-T1: Call `update_windows` before tiling in `TilingService`

- **Description:** In `TilingService._tile_windows_pipeline()` (or equivalent entry point), call `manager.update_windows(list_windows(...))` before invoking `tile_windows()`. This satisfies the spec note that the window list is refreshed on every tiling command.
- **Inputs / Outputs:** Input: existing `TilingService` pipeline. Output: `WindowManager` is refreshed with the current set of open windows before each tile operation.
- **Files expected to change:** `src/services/tiling.py`
- **Done criteria:** Opening or closing a window between two tile operations is reflected in the manager state used by the second operation.
- **Risks / Notes:** `TilingService` accesses `WindowManager` via the `AppState` singleton — no constructor change required. Confirm `AppState` exposes the shared `WindowManager` instance before implementing.

### M3-T2: Call `update_windows` at the start of `sort_windows`

- **Description:** `sort_windows` must call `manager.update_windows(list_windows(title_substring=title_filter))` before sorting so it always operates on the current window set. The `title_filter` parameter introduced in M2-T1 is what drives this enumeration.
- **Inputs / Outputs:** Input: `sort_windows` entry point with `title_filter`. Output: fresh window list loaded into manager before sort key is applied.
- **Files expected to change:** `src/windows/operations.py`
- **Done criteria:** A window opened after the last tile/sort and before a new sort call appears in the sorted output.

### M4-T1: Implement active-window fallback routing and minimal send in `dispatcher.py`

- **Description:** Implement the full dispatch flow in `src/windows/dispatcher.py`. Accept a `KeystrokeAction` and a `WindowManager`. **Target resolution:** if `action.target` is set, use that hwnd; if `action.target` is `None`, call `manager.get_active_window()` and use its hwnd; if `get_active_window()` returns `None`, return a failure `ExecutionResult` with a reason string. **Minimal send:** once the target hwnd is resolved, deliver the keystroke sequence to that window using `win32api`/`win32con` (e.g., `PostMessage` with `WM_KEYDOWN`/`WM_KEYUP`). This is required to make AC3 ("correctly sent to the active window") verifiable. The spec non-goal prohibits changing the *mechanism* (i.e., do not replace `PostMessage` with a different API) — it does not prohibit implementing it for the first time.
- **Inputs / Outputs:** Input: `KeystrokeAction` (keystrokes, optional target), `WindowManager`. Output: keystrokes delivered to resolved target hwnd, or failure `ExecutionResult`.
- **Files expected to change:** `src/windows/dispatcher.py`, `src/actions/keystroke.py` (if `KeystrokeAction` fields need to be defined)
- **Done criteria:** A `KeystrokeAction` with no target results in keystrokes being delivered to the foreground poker window; a `KeystrokeAction` with an explicit target delivers to that window; no active window returns a failure result.
- **Risks / Notes:** `PostMessage` is fire-and-forget and does not confirm delivery. `KeystrokeAction` is currently a stub in `src/actions/keystroke.py` — its fields (`keystrokes`, `target`) must be defined before the dispatcher can consume it.

### M5-T1: Update `docs/architecture/components.md`

- **Description:** Update the `4.1 Window Manager` responsibilities to include "maintaining a stateful list of known application windows" and "tracking the currently active window." Update the `4.3 Window Operations` responsibilities to include sorting and ordering operations.
- **Inputs / Outputs:** Input: current `components.md`. Output: both sections updated.
- **Files expected to change:** `docs/architecture/components.md`
- **Done criteria:** Both sections reflect the spec's Architectural Changes wording verbatim.

### M5-T2: Confirm `Window` type in `docs/architecture/domain-model.md`

- **Description:** Verify the `Window` entry includes all required fields: `hwnd`, `title`, `is_active`. Codebase exploration confirms `Window` and `last_focused` are already present in both the dataclass and the doc — this is a read-only verification step; no code changes are expected.
- **Inputs / Outputs:** Input: current `domain-model.md`. Output: confirmation that the entry matches; update only if a field is missing or misnamed.
- **Files expected to change:** `docs/architecture/domain-model.md` (no changes expected based on current state)
- **Done criteria:** `Window` entry in the doc matches the implemented dataclass fields; task is complete after visual confirmation with no edit required.

## 4) Edge Cases & Failure Modes

| Edge Case | Spec Requirement | Where Handled |
|---|---|---|
| Foreground window is not a tracked poker window | Active window is undefined | `_update_active_window()` in `manager.py` — sets `_active_hwnd = None`; `get_active_window()` returns `None` |
| `get_active_window()` returns `None` at dispatch time | Dispatch must not silently fail | `dispatcher.py` M4-T1 — returns failure `ExecutionResult` with reason |
| All tracked windows closed before dispatch | Same as above | Same as above |
| `sort_windows` called with empty window list | Must not crash | `sort_windows` returns empty list; manager state is empty |
| Two windows at identical position during sort | Sort must be deterministic | Use hwnd as secondary key — Python `list.sort` is stable |
| `update_windows` called while a window closes mid-enumeration | List may include a stale hwnd | `_update_active_window` cross-checks with `GetForegroundWindow`; stale hwnds will not match active |
| `WindowInfo` type mismatch at `update_windows` boundary | Runtime error | M1-T1 eliminates the undefined type |

## 5) Validation Checks (No Tests)

1. **Active window tracking:** Open two poker table windows. Focus one, then the other. Add a temporary log in `_update_active_window()` printing the active hwnd and title. Confirm the log reflects the correct foreground window on each focus change.

2. **`get_all_windows()` accuracy:** After calling `update_windows`, log the full window list. Confirm all open platform windows appear and no closed windows remain.

3. **Untracked foreground window:** Focus a non-poker window (e.g., Notepad). Trigger `_update_active_window()` and verify `get_active_window()` returns `None` and all `is_active` flags are `False`.

4. **`sort_windows` reordering:** Log `get_all_windows()` before and after calling `sort_windows` with a position key. Confirm the order changes and is left-to-right / top-to-bottom consistent with window screen positions.

5. **Tiling triggers list refresh:** Open or close a window between two tile operations. Confirm the second tile's pre-operation log shows the updated window count, not the stale count.

6. **No-target dispatch routing:** Add a temporary log in `dispatcher.py`: `"Dispatching to active window: {hwnd}"` vs `"Dispatching to explicit target: {hwnd}"`. Trigger a keystroke action with no target; confirm the active-window branch is taken and the correct hwnd is logged.

7. **No active window failure path:** With no tracked windows in foreground, trigger a no-target keystroke action. Confirm the returned `ExecutionResult` has `status=failure` and a non-empty `reason`.
