# Implementation Plan for Spec 008: Action Panel Commands

## 1) Summary

Build Action Panel command invocation for an MVP command catalog, with trigger-time active-window context, duplicate prevention (same command and context within 1000 ms), user-visible invocation feedback, and structured logging of outcomes. The plan keeps scope constrained to commands explicitly listed for MVP, allows invocation for all users in this phase, treats confirmation dismissal as cancelled when confirmation is required, and preserves resilience so one failed invocation does not block future invocations.

For MVP implementation and manual validation, the Action Panel surface is the existing tray command entry path.

## 2) Milestones

### Milestone 1: MVP Catalog and Invocation Contract Defined

- **Goal:** Define the MVP command catalog and normalize the invocation contract used by the Action Panel path.
- **Exit criteria:** Explicit MVP command list exists; each command has unique ID and user-facing label; only catalog commands are considered invocable.
- **Dependencies:** None.

### Milestone 2: Thin Vertical Slice (One Command End-to-End)

- **Goal:** Make one MVP command invocable from the Action Panel through the existing command-action path.
- **Exit criteria:** User can trigger one catalog command from panel UI, command executes against trigger-time active window context, and visible status is shown.
- **Dependencies:** M1.

### Milestone 3: Full MVP Command Exposure and Validation

- **Goal:** Expose all MVP commands from the panel and enforce request validation and deduplication.
- **Exit criteria:** All catalog commands are available; invalid requests return reason + next step; same command and context within 1000 ms executes at most once.
- **Dependencies:** M2.

### Milestone 4: Outcome Feedback, Logging, and Failure Isolation

- **Goal:** Standardize success/failure/cancelled outcomes with required log fields and non-blocking failure behavior.
- **Exit criteria:** Each invocation yields visible terminal outcome; logs include required fields; a failed invocation does not prevent subsequent invocations.
- **Dependencies:** M3.

### Milestone 5: Confirmation Policy and Compatibility Hardening

- **Goal:** Support command-level confirmation policy (SHOULD) and verify behavior consistency across supported desktop OS targets.
- **Exit criteria:** Commands can declare confirmation requirement; dismissed confirmation is marked cancelled with feedback + log; behavior is consistent on supported desktop targets.
- **Dependencies:** M4.

## 3) Task List (ordered)

### M1-T1: Add explicit MVP command catalog to spec and runtime source of truth

- **Description:** Create the explicit MVP command list required by the spec note; ensure each entry has unique command ID and label.
- **Inputs / Outputs:** Input: `specs/spec-008-action-panel-commands.md` open question. Output: resolved command list and matching runtime catalog structure.
- **Files/modules expected to change:** `specs/spec-008-action-panel-commands.md`, `src/commands/controller.py` (or adjacent command catalog module if extracted).
- **Done criteria:** Catalog is explicit, unique IDs are enforced, and only listed commands are eligible for Action Panel exposure.
- **Risks / Notes:** This is the primary planning dependency; avoid adding non-MVP commands.

### M1-T2: Define Action Panel invocation payload contract

- **Description:** Define the minimal invocation fields and required validation boundaries (command ID, context ID, actor when available).
- **Inputs / Outputs:** Input: spec functional requirements 5, 6, 10, 11. Output: documented runtime contract used by panel invocation path.
- **Files/modules expected to change:** `src/commands/intent.py`, `src/actions/planner.py`, `src/gui/tray.py` (or panel module once introduced).
- **Done criteria:** Invocation path has one canonical request shape with enough fields to validate, execute, and log.
- **Risks / Notes:** Keep contract implementation-agnostic and minimal; do not add fields outside spec needs.

### M2-T1: Add Action Panel command entry points in UI

- **Description:** Surface MVP command entries in the tray command UI path and wire user trigger events into command invocation.
- **Inputs / Outputs:** Input: MVP catalog from M1. Output: user can trigger a catalog command from panel controls.
- **Files/modules expected to change:** `src/gui/tray.py`.
- **Done criteria:** At least one MVP command can be triggered from panel UI and reaches command handling pipeline.
- **Risks / Notes:** Keep scope to command invocation only; no panel redesign.

### M2-T2: Capture trigger-time active-window context snapshot

- **Description:** Resolve and snapshot active window identifier at trigger time and carry it through invocation lifecycle.
- **Inputs / Outputs:** Input: panel trigger event and `WindowManager`. Output: immutable trigger-time context attached to invocation.
- **Files/modules expected to change:** `src/windows/manager.py`, `src/actions/planner.py`, `src/windows/dispatcher.py`.
- **Done criteria:** Command execution uses the trigger snapshot even if active window changes before completion.

### M2-T3: Show initial visible feedback state quickly

- **Description:** Add immediate UI status for started invocation so the user receives initial visible feedback.
- **Inputs / Outputs:** Input: invocation trigger event. Output: pending/running feedback visible to user.
- **Files/modules expected to change:** `src/gui/tray.py`.
- **Done criteria:** Initial visible status appears during invocation flow and can be measured against 500 ms p95 requirement.

### M3-T1: Enforce command allowlist and request validation

- **Description:** Reject commands not in MVP catalog and validate required invocation fields before execution.
- **Inputs / Outputs:** Input: invocation payload and catalog. Output: accepted valid requests; rejected invalid requests with reason + next step.
- **Files/modules expected to change:** `src/commands/controller.py`, `src/actions/planner.py`.
- **Done criteria:** Invalid requests are not executed and produce actionable user-facing validation feedback.

### M3-T2: Implement duplicate execution guard (1000 ms)

- **Description:** Deduplicate by command ID + context ID within 1000 ms window.
- **Inputs / Outputs:** Input: invocation stream with timestamps. Output: at-most-once execution for duplicate window.
- **Files/modules expected to change:** `src/actions/planner.py`, `src/commands/controller.py` (or invocation coordinator module).
- **Done criteria:** Repeated trigger of same command/context within 1000 ms does not execute more than once.
- **Risks / Notes:** Ensure dedupe key uses context identifier, not UI event identity.

### M4-T1: Standardize terminal outcomes (success/failure/cancelled)

- **Description:** Normalize invocation result states and ensure one terminal outcome is emitted per invocation.
- **Inputs / Outputs:** Input: execution result/failure paths/confirmation dismissal. Output: single terminal status for UI and logs.
- **Files/modules expected to change:** `src/windows/dispatcher.py`, `src/actions/keystroke.py`, `src/gui/tray.py`.
- **Done criteria:** Every invocation ends in success, failure, or cancelled and surfaces in the panel.

### M4-T2: Add required invocation logging fields

- **Description:** Emit required log fields for all invocations and include error details on failures.
- **Inputs / Outputs:** Input: invocation lifecycle events. Output: structured log entries with command ID, timestamp, actor (if available), context ID, outcome, and failure details.
- **Files/modules expected to change:** `src/commands/controller.py`, `src/actions/planner.py`, `src/windows/dispatcher.py`.
- **Done criteria:** Log stream contains required fields for success/failure/cancelled outcomes.

### M4-T3: Isolate failures so future invocations remain available

- **Description:** Ensure command execution exceptions are contained and do not disable later command processing.
- **Inputs / Outputs:** Input: runtime execution failures. Output: subsequent invocation path remains operational.
- **Files/modules expected to change:** `src/actions/planner.py`, `src/windows/dispatcher.py`, `src/gui/tray.py`.
- **Done criteria:** After a failed invocation, another command can be invoked successfully without restart.

### M5-T1: Add command-level confirmation policy handling

- **Description:** Support optional confirmation-required commands and handle dismissal as cancelled.
- **Inputs / Outputs:** Input: command metadata declaring confirmation requirement. Output: confirmation-gated invocation path and cancelled outcomes on dismissal.
- **Files/modules expected to change:** `src/commands/controller.py`, `src/gui/tray.py`.
- **Done criteria:** Confirmation-required command prompts user; dismissal yields cancelled feedback and cancelled log outcome.

### M5-T2: Optional grouping support for discoverability (MAY)

- **Description:** Add optional grouping metadata and panel grouping display for catalog commands.
- **Inputs / Outputs:** Input: command catalog metadata. Output: grouped display only (no behavior/permission differences).
- **Files/modules expected to change:** `src/commands/controller.py`, `src/gui/tray.py` (or action panel widget).
- **Done criteria:** Commands can be displayed in groups without affecting execution semantics.

### M5-T3: Incremental rollout sequence

- **Description:** Roll out in controlled stages: single command, full MVP catalog, confirmation-enabled subset.
- **Inputs / Outputs:** Input: completed milestones M2-M5. Output: staged enablement checklist used during release.
- **Files/modules expected to change:** `specs/spec-008-action-panel-commands-plan.md`, release notes/config documentation as needed.
- **Done criteria:** Rollout gates are documented with clear go/no-go checks for each stage.

## 4) Edge Cases & Failure Modes

| Failure mode | Spec requirement | Where handled |
|---|---|---|
| Command ID not in MVP catalog | Only MVP commands can be exposed/invoked | Validation gate in command invocation path (`src/commands/controller.py` / planner path) |
| Missing/invalid invocation inputs | Reject with actionable message (reason + next step) | Validation stage before execution (`src/actions/planner.py`) |
| Active window changes after trigger | Use trigger-time context snapshot for full lifecycle | Context capture at trigger and carry-through (`src/windows/manager.py` + invocation coordinator) |
| Duplicate trigger burst | At-most-once execution for same command/context within 1000 ms | Dedupe guard in invocation coordinator (`src/actions/planner.py`) |
| Required confirmation dismissed | Must become cancelled outcome with feedback + log | Confirmation branch in Action Panel UI path (`src/gui/tray.py` / panel module) |
| Command execution failure | Must not block future invocations | Failure isolation in execution and dispatcher path (`src/windows/dispatcher.py`) |
| Logging missing required fields | Must log required invocation/outcome fields | Structured logging at invocation lifecycle points (`src/commands/controller.py`, `src/actions/planner.py`) |
| No feedback after trigger | Must show initial visible feedback within 500 ms p95 | UI status emission immediately on trigger (`src/gui/tray.py` / panel module) |

## 5) Validation Checks (No Tests)

1. Open the Action Panel and confirm only MVP catalog commands are visible; no extra commands appear.
2. Trigger a valid command and verify initial visible feedback appears immediately, then a terminal outcome is shown.
3. Trigger an invalid command request (for example, malformed payload via debug path) and verify user feedback includes both reason and next step.
4. Trigger the same command for the same active window repeatedly within 1 second and verify only one execution occurs.
5. Trigger a command, switch focus to another window before completion, and verify execution uses the original trigger-time active window context.
6. Force one command invocation to fail and verify a subsequent command can still run without restarting the app.
7. Inspect logs for a successful invocation and verify command ID, timestamp, context ID, actor (if present), and outcome are recorded.
8. Inspect logs for a failed invocation and verify error details are included.
9. Trigger a confirmation-required command, dismiss the confirmation, and verify visible `cancelled` outcome and cancelled log entry.
