# Spec 003: Multi-Monitor Tiling

## Goal

To enable tiling windows across the combined area of multiple monitors, treating them as a single virtual display space.

## Non-Goals

- This spec does not introduce a new graphical interface for selecting monitor groups. The behavior will be controlled via the existing `active_monitor_indices` configuration.
- Tiling logic for single monitors will not be affected.

## User Stories

- As a user with a multi-monitor setup, I want to press a hotkey and have my poker tables tiled across all of my specified monitors, so I can see all of them at once.

## Functional Requirements

1.  The system MUST check the `active_monitor_indices` in the `tiling` section of `data/config.json` when the tiling hotkey is pressed.
2.  If `active_monitor_indices` contains two or more indices, the system MUST calculate the combined virtual work area of these monitors. The combined area is the bounding box of the work rectangles of all specified monitors.
3.  The system MUST tile the selected windows within this combined virtual work area.
4.  If `active_monitor_indices` contains fewer than two indices, the existing single-monitor tiling logic MUST be used.
5.  The `hotkey_monitor_index` setting MUST be ignored when multi-monitor tiling is active (i.e., when `active_monitor_indices` has 2 or more items).

## Non-Functional Requirements

- The calculation of the combined monitor area should be efficient and not introduce noticeable delay.
- The feature should be disabled by default if `active_monitor_indices` is not configured or has less than two monitors.

## Acceptance Criteria

- [ ] When the tiling hotkey is pressed and `active_monitor_indices` is `[0, 1]`, windows are tiled across the combined space of monitor 0 and monitor 1.
- [ ] The calculation for the combined work area correctly identifies the minimum top, minimum left, maximum bottom, and maximum right coordinates of the specified monitors' work areas.
- [ ] If `active_monitor_indices` is `[0]`, only monitor 0 is used for tiling.
- [ ] If `active_monitor_indices` is not present, the default single-monitor hotkey behavior is preserved.

## Notes / Open Questions

- We need to decide how to handle non-rectangular arrangements of monitors (e.g., L-shapes). The initial implementation will use a simple bounding box, which might leave empty space. This is acceptable for now.
