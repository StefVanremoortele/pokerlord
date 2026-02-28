# Spec 005: Configurable Default Window Size for Tiling

## Goal

To allow users to define a default width and height for windows when using the grid tiling layout.

## Non-Goals

- This does not affect the vertical or horizontal tiling modes.
- This does not introduce a GUI for configuring the size.

## User Stories

- As a user, I want to set a specific size for my tiled windows in the config file so that they always have a consistent and predictable layout.

## Functional Requirements

1.  The system MUST read a `default_window_size` property from the `tiling` section of `data/config.json`.
2.  The `default_window_size` property MUST be an array containing two integers, `[width, height]`.
3.  When tiling in grid mode, if `default_window_size` is present and valid, the system MUST use this size for all windows in the grid.
4.  If `default_window_size` is not present or invalid, the system MUST fall back to using the size of the first window in the list as the template.

## Acceptance Criteria

- [ ] Adding `"default_window_size": [500, 350]` to the `tiling` section of the config results in all tiled windows being 500 pixels wide and 350 pixels high.
- [ ] Removing the `default_window_size` property from the config causes the tiling to revert to using the first window's size.
- [ ] The grid of windows is centered on the target monitor (or combined monitor area).

## Notes / Open Questions

- None.
