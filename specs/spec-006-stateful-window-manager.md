# Spec 006: Stateful Window Manager

## Goal

To enhance the Window Manager to maintain a stateful list of known windows, track the active window, and provide operations for sorting and ordering them.

## Non-Goals

- This spec does not introduce any new GUI elements for managing windows.
- It does not change the low-level keystroke dispatch mechanism.

## User Stories

- As a user, I want the application to be aware of all my open poker tables so that I can cycle through them with a hotkey.
- As a user, I want the application to send my commands to my currently active table, so I don't have to manually select it.

## Functional Requirements

1.  The `WindowManager` MUST maintain a list of `Window` objects for all windows belonging to active platforms.
2.  Each `Window` object MUST contain at least the following information: `hwnd`, `title`, and an `is_active` flag.
3.  The `WindowManager` MUST track which window is currently active. The active window is defined as the window that last had foreground focus.
4.  The `WindowManager` MUST provide a method to get the currently active window.
5.  The `WindowManager` MUST provide methods to sort its list of windows (e.g., by position).
6.  When a keystroke action is dispatched without an explicit target, it MUST be sent to the currently active window.

## Architectural Changes

-   **`docs/architecture/components.md`**:
    -   The responsibilities of the `4.1 Window Manager` will be updated to include "maintaining a stateful list of known application windows" and "tracking the currently active window."
    -   The responsibilities of `4.3 Window Operations` will be updated to include sorting and ordering operations.
-   **`docs/architecture/domain-model.md`**:
    -   A new domain type, `Window`, will be introduced to represent a window and its state.

## Acceptance Criteria

- [ ] The `WindowManager` can return a list of all known platform windows.
- [ ] The `WindowManager` can identify and return the currently active window.
- [ ] Keystroke actions with no target are correctly sent to the active window.
- [ ] A new `sort_windows` method in `WindowOperations` correctly reorders the windows in the `WindowManager`.

## Notes / Open Questions

- How frequently should the window list be updated? For now, we will update it on every tiling or sorting command.
