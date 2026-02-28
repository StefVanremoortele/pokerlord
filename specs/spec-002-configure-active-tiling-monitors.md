# Spec 002: Configure Active Tiling Monitors

## Goal

To allow users to specify a list of active monitors for tiling operations. This provides more control over the "Tile Windows" tray menu by showing only the desired monitors.

## Non-Goals

- This spec does not alter existing tiling modes or layouts.
- It does not introduce a graphical interface for selecting active monitors; configuration will be done via the configuration file.

## User Stories

- As a user with three monitors, I want to configure the application to only show two of them in the tiling menu, so I don't accidentally tile windows on my primary monitor.
- As a developer, I want a clear configuration option to filter the list of monitors available for tiling.

## Functional Requirements

1.  The system MUST read an `active_monitor_indices` array from the `tiling` section of the `data/config.json` file.
2.  If `active_monitor_indices` is present and is a non-empty array of integers, the "Tile Windows" tray submenu MUST only display monitors whose indices are in this array.
3.  If `active_monitor_indices` is not present, is not an array, or is an empty array, the "Tile Windows" tray submenu MUST display all available monitors.
4.  The tiling hotkey (bound to `hotkey_monitor_index`) MUST be disabled if `hotkey_monitor_index` is not in the `active_monitor_indices` list (if the list is configured and non-empty).

## Non-Functional Requirements

- The change should not negatively impact performance when listing monitors.
- The configuration should be optional and backward-compatible. If `active_monitor_indices` is not present, the application's behavior should remain unchanged.

## Acceptance Criteria

- [ ] A new `active_monitor_indices` array can be added to the `tiling` section of `config.json`.
- [ ] If `active_monitor_indices` is set to `[0, 2]`, only monitors with index 0 and 2 appear in the "Tile Windows" tray submenu.
- [ ] If `active_monitor_indices` is not present or is `[]`, all connected monitors appear in the submenu.
- [ ] If the hotkey is configured for monitor 1, but `active_monitor_indices` is `[0, 2]`, pressing the hotkey does nothing.

## Notes / Open Questions

- None at this time.
