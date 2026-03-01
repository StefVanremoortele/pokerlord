# Spec 012: Master-Stack Focus Layout

## Goal

Provide a tiling layout mode where one focused (master) window is larger and all other windows are placed in a secondary stack that shares the remaining space, so users can prioritize one active table while still keeping all other tables visible.

## Non-Goals

- This spec does not define automatic focus changes based on window activity.
- This spec does not define per-window pinning, locking, or exclusion rules.
- This spec does not define animation behavior during layout updates.
- This spec does not define profile-specific visual styling for focused and stacked windows.

## User Stories

- As a user, I want one table to be visually dominant so I can act faster on the active table.
- As a user, I want all non-focused tables to remain visible in a consistent stack.
- As a user, I want to switch which table is master without changing the overall layout mode.

## Functional Requirements

1. The system MUST provide a layout mode named `master-stack`.
2. Eligible window means a window that satisfies existing tiling eligibility rules and is not minimized at layout time.
3. The system MUST select the current focused eligible window as the master window when two or more eligible windows are tiled in `master-stack` mode.
4. The system MUST designate exactly one master window when two or more eligible windows are tiled in `master-stack` mode, except when the current master becomes ineligible after layout, in which case no master is assigned until an explicit re-tile action.
5. The system MUST place all other eligible windows in the stack region, sharing the remaining space not used by the master window.
6. The system MUST arrange stack windows in a vertical stack within the stack region.
7. The system MUST ensure stack windows are non-overlapping and fully contained within the target tiling area.
8. The system MUST preserve layout determinism so the same window ordering and inputs produce the same master and stack placements.
9. The system MUST support changing which window is the master window using an explicit focus action.
10. The system MUST re-apply `master-stack` placement after a master change without requiring a mode change.
11. The system MUST define behavior for fewer than two windows:
   - with one window, that window uses the full target tiling area;
   - with zero windows, no placement action occurs.
12. The system MUST maintain the existing tiling boundary rules for monitor and workspace constraints.
13. The system SHOULD support a configurable master region size ratio with default `0.60` and allowed range `0.50` to `0.80`.
14. The system MAY support configuring which side of the target area contains the master region, with allowed values `left` and `right`.
15. If the current master window becomes ineligible during operation, the system MUST not auto-assign a replacement master and MUST wait for the next explicit re-tile action.

## Non-Functional Requirements

- Re-tiling in `master-stack` mode MUST complete within 200 ms at p95 for up to 12 windows under normal operating conditions.
- Repeated layout application with unchanged inputs MUST produce placements within +/-2 pixels per window edge.
- Master change and re-layout operations MUST NOT block future tiling operations after a failure.
- Behavior MUST be consistent across supported desktop platforms when equivalent window-management permissions are available.

## Acceptance Criteria

- [ ] When 5 windows are tiled in `master-stack` mode, exactly 1 window is master and 4 windows are placed in the stack region.
- [ ] Given multiple eligible windows, entering `master-stack` selects the currently focused eligible window as master.
- [ ] The master window has a larger visible area than any individual stack window.
- [ ] Stack windows are arranged as a vertical stack in the non-master region without overlap.
- [ ] Triggering a master-change action reassigns the master window and re-applies layout in `master-stack` mode.
- [ ] The master ratio defaults to 60% and accepts configured values from 50% to 80%.
- [ ] Master side supports left and right values and defaults to left.
- [ ] If the master window becomes ineligible, no replacement master is assigned until the next explicit re-tile action.
- [ ] With 1 window, the window occupies the full target tiling area.
- [ ] With 0 windows, no placement action is performed.
- [ ] Applying `master-stack` repeatedly with unchanged inputs keeps each window within +/-2 px per edge versus prior placement.
- [ ] Re-tiling completes within 200 ms at p95 for up to 12 windows under normal operating conditions.

## Notes / Open Questions

- Confirm whether there should be user-visible feedback when no master is assigned after the current master becomes ineligible.
