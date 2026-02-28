# Spec 006: Window Manager Tiling

## Goal

Provide a window manager that lets the user select a set of windows and tile them in a grid layout on a chosen monitor. The user triggers tiling manually; the system arranges the selected windows to fill the target monitor's work area without overlap.

## Non-Goals

- Automatic re-tiling in response to window open, close, move, or resize events.
- Layouts other than grid (e.g., master+stack, vertical/horizontal split).
- Persistent tiling state across application restarts.
- Window grouping, workspaces, or virtual desktops.
- Window decoration or theming.

## User Stories

- As a user, I want to pick several open windows and tile them across my chosen monitor so I can see all of them at once.
- As a user, I want to choose which monitor the tiling targets so I can keep other monitors undisturbed.
- As a user, I want the grid to adapt to the number of selected windows so the layout looks balanced regardless of count.

## Functional Requirements

1. The system MUST enumerate all available monitors and expose them for selection.
2. The system MUST allow the user to select a target monitor by its identifier or index.
3. The system MUST allow the user to select one or more open, visible windows to include in the tiling operation.
4. The system MUST arrange the selected windows in a grid layout within the work area of the target monitor.
5. The system MUST calculate grid dimensions (rows and columns) automatically based on the number of selected windows.
6. The system MUST resize and reposition each selected window so that all windows fill the monitor's work area with no overlap and minimal gaps (no more than 1 pixel between adjacent windows, if any).
7. The system MUST respect the monitor's work area (excluding taskbars and system-reserved regions).
8. The system MUST only tile when the user explicitly triggers the operation; it MUST NOT tile automatically.
9. The system MUST handle edge cases:
   - If zero windows are selected, the system MUST display a message indicating no windows were selected and take no tiling action.
   - If one window is selected, the system MUST maximize that window within the target monitor's work area.
10. The system SHOULD preserve the z-order of the selected windows after tiling.

## Non-Functional Requirements

- The tiling operation MUST complete within 500 ms for up to 20 selected windows.
- The system MUST work on Windows 10 and later.
- The system MUST support monitors with different resolutions and DPI scaling.
- The system SHOULD not flicker or produce visible intermediate states while repositioning windows.

## Acceptance Criteria

- [ ] User can enumerate and select a target monitor (including monitor 3 or any other index).
- [ ] User can select a subset of open, visible windows.
- [ ] Triggering the tile operation arranges selected windows in a grid on the chosen monitor.
- [ ] A single selected window is maximized to the monitor's work area.
- [ ] Zero selected windows produces an informational message with no layout change.
- [ ] Grid dimensions adapt automatically (e.g., 4 windows = 2x2, 5 windows = 3+2 or 2+3 row arrangement).
- [ ] Tiled windows stay within the work area boundaries (no overlap with taskbar).
- [ ] Tiling works correctly on monitors with different DPI scaling.
- [ ] The entire tile operation completes in under 500 ms for 20 windows.
- [ ] No automatic re-tiling occurs when windows are opened, closed, or resized after tiling.

## Notes / Open Questions

- Should the grid prefer more columns or more rows when the window count does not form a perfect square? (e.g., 5 windows: 3 columns x 2 rows vs. 2 columns x 3 rows)
- Should there be a configurable gap/margin between tiled windows, or should they be flush?
- How should minimized or hidden windows be handled in the selection list — excluded entirely, or shown as disabled?
