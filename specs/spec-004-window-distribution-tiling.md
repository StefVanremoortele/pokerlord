# Spec 004: Window Distribution Tiling

## Goal

To distribute a set of windows evenly across multiple specified monitors, tiling a subset of windows on each monitor.

## Non-Goals

- This spec does not change the tiling layout (e.g., grid, vertical) on any individual monitor.
- It does not replace the multi-monitor spanning feature; it provides an alternative tiling strategy. For now, this will be the default behavior when multiple `active_monitor_indices` are present.

## User Stories

- As a user with many poker tables and two monitors, I want the application to automatically tile half of my tables on one monitor and half on the other, so I can have an organized workspace.

## Functional Requirements

1.  When the tiling hotkey is triggered with multiple `active_monitor_indices`, the system MUST count the total number of windows to be tiled (`N`) and the total number of target monitors (`M`).
2.  The system MUST calculate the base number of windows per monitor (`N // M`) and the number of monitors that will receive an extra window (`N % M`).
3.  The system MUST iterate through the target monitors (sorted by index) and assign the calculated number of windows to each.
4.  For each monitor, the system MUST call the existing single-monitor tiling logic for its assigned subset of windows.
5.  This distribution logic MUST only activate when there are more windows than monitors. If `N <= M`, windows should be placed one per monitor, with no tiling.

## Acceptance Criteria

- [ ] Given 7 windows and 3 monitors, the windows are distributed as 3, 2, and 2 across the monitors.
- [ ] Given 6 windows and 3 monitors, the windows are distributed as 2, 2, and 2.
- [ ] Given 2 windows and 3 monitors, one window is moved to the first monitor and the second window is moved to the second monitor, without being resized.
- [ ] The tiling on each individual monitor still respects the layout modes (grid, vertical, etc.).

## Notes / Open Questions

- We need to decide how to handle the `mode` parameter. For now, the same mode will be applied to all monitors in the group.
