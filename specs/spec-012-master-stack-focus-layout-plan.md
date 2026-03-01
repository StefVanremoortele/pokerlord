# Implementation Plan for Spec 012: Master-Stack Focus Layout

## 1) Summary

Implement a new tiling mode named `master-stack` where the currently focused eligible window is the master and all other eligible windows are arranged in a vertical stack within the remaining region. The plan preserves existing tiling boundary rules, enforces deterministic placement, supports configurable master ratio (default `0.60`, range `0.50-0.80`) and optional side (`left`/`right`, default `left`), and applies the explicit behavior that no replacement master is auto-assigned when the current master becomes ineligible until the next explicit re-tile action.

## 2) Milestones

### Milestone 1: Master-Stack Placement Engine

- **Goal:** Add `master-stack` geometry computation and application to window operations.
- **Exit criteria:** `master-stack` can place 0/1/N windows with one larger master, vertical non-overlapping stack, and bounded in-monitor/workspace placements.
- **Dependencies:** None.

### Milestone 2: Configuration and Mode Wiring

- **Goal:** Wire runtime configuration for mode, ratio, and side into the tiling pipeline.
- **Exit criteria:** Tiling reads normalized config values, clamps invalid ratio inputs, falls back to default side, and dispatches placement using `master-stack` when selected.
- **Dependencies:** M1.

### Milestone 3: Master Selection and Explicit Re-Layout Flow

- **Goal:** Enforce focused-master selection and explicit master-change behavior.
- **Exit criteria:** Entering `master-stack` selects the currently focused eligible window; explicit focus action re-applies layout with the new master; master ineligibility does not trigger auto-reassignment.
- **Dependencies:** M1, M2.

### Milestone 4: Resilience, Observability, and Rollout

- **Goal:** Ensure failure isolation, operational visibility, and incremental enablement.
- **Exit criteria:** Layout failures do not block future tiling, logs expose placement decisions/outcomes and timing for manual p95 checks, and rollout steps are documented.
- **Dependencies:** M3.

## 3) Task List (ordered)

### M1-T1: Add `master-stack` mode branch to tiling operations

- **Description:** Extend tiling mode dispatch so `master-stack` is a first-class mode without altering existing `grid`, `vertical`, or `horizontal` behavior.
- **Inputs / Outputs:** Input: target monitor/work area bounds and ordered `hwnd` set. Output: mode-specific placement path selection.
- **Files/modules expected to change:** `src/windows/operations.py`.
- **Done criteria:** `master-stack` path executes when mode is selected; existing modes still behave unchanged.

### M1-T2: Implement master and vertical stack partitioning

- **Description:** Compute one master region and one stack region, then split stack region top-to-bottom for secondary windows.
- **Inputs / Outputs:** Input: bounds, selected master `hwnd`, secondary `hwnd` list, ratio and side values. Output: deterministic placement map `hwnd -> (x, y, w, h)`.
- **Files/modules expected to change:** `src/windows/operations.py`.
- **Done criteria:** Master is larger than any individual stack window; stack windows do not overlap and stay within bounds.
- **Risks/notes:** Integer rounding should remain stable across repeated runs.

### M1-T3: Handle `N=0` and `N=1` behavior in `master-stack`

- **Description:** Apply explicit fewer-than-two-window rules from the spec.
- **Inputs / Outputs:** Input: eligible window count at placement time. Output: no action for zero windows and full-area placement for one window.
- **Files/modules expected to change:** `src/windows/operations.py`.
- **Done criteria:** `N=0` produces no placement action; `N=1` occupies full target tiling area.

### M2-T1: Add tiling defaults for master-stack config

- **Description:** Add default config keys for mode, master ratio, and master side while preserving backward compatibility with existing config files.
- **Inputs / Outputs:** Input: current config defaults and merge logic. Output: persisted defaults for missing keys.
- **Files/modules expected to change:** `src/config/store.py`, `data/config.json` (as written by merge defaults).
- **Done criteria:** App startup produces deterministic defaults when keys are absent.

### M2-T2: Normalize and validate mode/ratio/side at runtime

- **Description:** Normalize tiling settings so ratio is bounded to `0.50-0.80`, side is constrained to `left|right` with default `left`, and invalid mode values fall back safely.
- **Inputs / Outputs:** Input: raw `tiling` config object. Output: normalized `mode`, `master_ratio`, `master_side` used by tiling service.
- **Files/modules expected to change:** `src/services/tiling.py`.
- **Done criteria:** Invalid config values do not crash tiling and resolve to spec-compliant defaults.

### M2-T3: Pass normalized master-stack settings through tiling pipeline

- **Description:** Ensure service pipeline forwards normalized mode and settings into placement calls for single and multi-monitor flows.
- **Inputs / Outputs:** Input: normalized tiling settings and monitor distribution result. Output: per-monitor tiling invocation with resolved mode parameters.
- **Files/modules expected to change:** `src/services/tiling.py`, `src/windows/operations.py`.
- **Done criteria:** Selected mode and settings are consistently applied across monitor distribution paths.

### M3-T1: Select focused eligible window as master on entry

- **Description:** At `master-stack` application time, choose the currently focused eligible window as master when two or more eligible windows exist.
- **Inputs / Outputs:** Input: tracked windows with foreground/active state and eligibility filtering. Output: selected master `hwnd` for placement.
- **Files/modules expected to change:** `src/services/tiling.py`, `src/windows/manager.py` (if active-state resolution adjustment is needed), `src/windows/operations.py`.
- **Done criteria:** Entering `master-stack` with multiple eligible windows uses focused eligible window as master.
- **Risks/notes:** If focused window is not eligible, deterministic fallback handling should remain explicit in logs.

### M3-T2: Re-apply layout after explicit master-change action

- **Description:** Ensure explicit focus actions trigger `master-stack` re-layout so the newly focused eligible window becomes master without changing mode.
- **Inputs / Outputs:** Input: explicit focus action outcome (for example cycle next/prev) and active mode. Output: re-applied `master-stack` placement.
- **Files/modules expected to change:** `src/main.py`, `src/commands/action_panel.py`, `src/services/tiling.py`.
- **Done criteria:** After explicit focus action, layout updates and master changes accordingly.

### M3-T3: Enforce no auto-replacement after master ineligibility

- **Description:** Implement post-layout ineligibility behavior so no replacement master is assigned until explicit re-tile.
- **Inputs / Outputs:** Input: current master eligibility state during runtime. Output: no auto-assignment state until explicit re-tile trigger.
- **Files/modules expected to change:** `src/services/tiling.py`, `src/windows/operations.py`.
- **Done criteria:** When current master becomes ineligible, system does not auto-pick a new master.

### M4-T1: Add structured layout and outcome logging

- **Description:** Emit structured logs for mode, selected master, ratio, side, stack count, and outcome/failure details.
- **Inputs / Outputs:** Input: tiling invocation lifecycle events. Output: log records sufficient for manual behavior verification.
- **Files/modules expected to change:** `src/services/tiling.py`, `src/windows/operations.py`.
- **Done criteria:** Logs can confirm master selection, layout parameters, and failure reasons per invocation.

### M4-T2: Add timing instrumentation for manual p95 verification

- **Description:** Capture start/end timestamps for re-tiling operations to support manual p95 checks against the 200 ms objective.
- **Inputs / Outputs:** Input: re-tiling call path. Output: timestamped duration logs for sampled runs.
- **Files/modules expected to change:** `src/services/tiling.py`.
- **Done criteria:** Operators can compute p95 from logs under normal operating conditions.

### M4-T3: Document rollout and runtime configuration

- **Description:** Document how to enable `master-stack`, set ratio/side, and run manual smoke verification.
- **Inputs / Outputs:** Input: final config contract and runtime behavior. Output: concise operator guidance.
- **Files/modules expected to change:** `README.md` and/or existing docs path in repository.
- **Done criteria:** A user can configure and verify `master-stack` behavior without reading source code.

## 4) Edge Cases & Failure Modes

| Failure mode | Spec requirement | Where handled |
|---|---|---|
| No eligible windows | With `0` windows, no placement action occurs | `src/services/tiling.py`, `src/windows/operations.py` |
| Exactly one eligible window | With `1` window, full target area is used | `src/windows/operations.py` |
| Focused window not eligible | Master selection must remain deterministic and spec-compliant | `src/services/tiling.py` |
| Current master becomes ineligible | No replacement master until explicit re-tile | `src/services/tiling.py`, `src/windows/operations.py` |
| Invalid ratio config | Ratio constrained to `0.50-0.80`, default `0.60` | `src/services/tiling.py`, config defaults in `src/config/store.py` |
| Invalid side config | Side constrained to `left|right`, default `left` | `src/services/tiling.py`, config defaults in `src/config/store.py` |
| Placement call failure for one window | Failure must not block future tiling operations | `src/windows/operations.py`, `src/services/tiling.py` |
| Repeated re-tile drift | Placements must remain within `+/-2 px` per edge | `src/windows/operations.py` (placement comparison/instrumentation) |

## 5) Validation Checks (No Tests)

1. Set `tiling.mode` to `master-stack` and tile 5 eligible windows; confirm exactly 1 master and 4 vertical stack windows.
2. Confirm master window is larger in visible area than each individual stack window.
3. Trigger explicit focus change (for example cycle next/prev) and confirm `master-stack` re-applies with new master.
4. Minimize or close the current master and confirm no replacement master is auto-assigned until explicit re-tile.
5. Set `master_ratio` to `0.50` and `0.80` and confirm geometry changes respect configured bounds.
6. Provide invalid ratio/side values and confirm safe fallback to default values with warning logs.
7. Tile with one eligible window and verify it fills full target tiling area; tile with zero and verify no placement action.
8. Reapply tiling repeatedly with unchanged inputs and confirm each window stays within `+/-2 px` per edge.
9. Collect timestamped re-tiling logs across representative runs (up to 12 windows) and manually verify p95 is within 200 ms under normal operating conditions.
