# Spec 008: Action Panel Commands

## Goal

Enable users to trigger a defined set of application actions directly from the Action Panel so common workflows can be completed quickly and consistently without relying on separate controls or hidden shortcuts.

This release is limited to an MVP subset of commands and does not include unrestricted command expansion.

## Non-Goals

- This spec does not define visual redesign of the Action Panel.
- This spec does not introduce automation scripting or macro composition.
- This spec does not change platform-specific command execution internals.

## User Stories

- As a user, I want to see available actions in one place so I can execute them quickly.
- As a user, I want each action to have predictable behavior so I can trust the result.
- As a user, I want clear feedback after triggering an action so I know whether it succeeded.

## MVP Command Catalog

- `tile_windows` - Tile Windows
- `cycle_next` - Cycle Next Window
- `cycle_prev` - Cycle Previous Window

## Functional Requirements

1. The system MUST support invoking commands from the Action Panel.
2. The system MUST define an MVP command catalog for the Action Panel. Each command in the catalog MUST include a unique command identifier and a user-facing label.
3. The system MUST expose only commands listed in the MVP command catalog for this release.
4. The system MUST allow all users to invoke Action Panel commands in this phase.
5. The system MUST validate command inputs before execution and reject invalid requests with an actionable error message that includes a reason and a next step.
6. The system MUST execute commands against a trigger-time context that includes the active window identifier.
7. The system MUST snapshot context at trigger time and MUST use that snapshot for the full invocation lifecycle.
8. The system MUST prevent duplicate execution by allowing at most one execution for the same command identifier and same context within a 1000 ms window.
9. The system MUST provide success, failure, or cancelled feedback for each command invocation.
10. The system MUST record command invocations and outcomes in application logs.
11. The system MUST log, at minimum: command identifier, trigger timestamp, actor identifier (when available), context identifier, final outcome status, and error details for failures.
12. The system SHOULD allow commands to declare whether user confirmation is required before execution.
13. If a required confirmation is dismissed, the system MUST mark the invocation as cancelled, show cancelled feedback, and log the cancelled outcome.
14. The system MAY support optional command grouping in the Action Panel for discoverability.

## Non-Functional Requirements

- Initial visible command feedback MUST be shown within 500 ms from user trigger at p95 under normal operating conditions.
- Command execution handling MUST ensure failures in one command do not block future command invocations.
- Action Panel command behavior MUST be consistent across desktop operating systems supported by the product.
- Command labels and feedback messages SHOULD use clear, concise language suitable for non-technical users.

## Acceptance Criteria

- [ ] Users can trigger Action Panel commands through the panel interface.
- [ ] Only commands listed in the MVP command catalog are available from the Action Panel.
- [ ] Invalid command requests are rejected with an error message that includes a reason and next step.
- [ ] Each command invocation produces visible success, failure, or cancelled feedback.
- [ ] Repeated triggers of the same command in the same context within 1000 ms execute at most once.
- [ ] Command invocations are logged with command identifier, trigger timestamp, actor identifier (when available), context identifier, and final outcome status.
- [ ] Failed invocations include error details in logs.
- [ ] Command execution remains available after a prior command failure.
- [ ] Initial visible feedback appears within 500 ms at p95 under normal operating conditions.

## Notes / Open Questions

- None.
