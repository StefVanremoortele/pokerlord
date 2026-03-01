# Spec 010: Foreground Window Click Actions

## Goal

Allow users to trigger mouse click actions on the foreground window through either voice commands or keyboard shortcuts, using click positions configured per platform profile so the same high-level action can be executed consistently across supported poker clients.

## Non-Goals

- This spec does not define computer-vision or OCR-based target detection.
- This spec does not define drag, scroll, or gesture actions.
- This spec does not define multi-step macros or automation scripts.
- This spec does not define profile authoring UI beyond reading configured positions.

## User Stories

- As a user, I want to trigger a click action by voice so I can act hands-free.
- As a user, I want to trigger the same click action by keyboard shortcut so I have a fallback input method.
- As a user, I want each platform profile to define its own click coordinates so actions map correctly per client layout.

## Functional Requirements

1. The system MUST support invoking click actions from at least two trigger sources: voice command and keyboard shortcut.
2. The system MUST execute click actions only against the current foreground window at trigger time.
3. The system MUST support per-platform-profile click position configuration for each click action identifier.
4. The system MUST resolve the active platform profile at trigger time before executing a click action.
5. The system MUST map each trigger (voice phrase or keyboard shortcut) to a configured click action identifier.
6. The system MUST reject click execution when the active platform profile does not define the requested click action position.
7. The system MUST reject click execution when no eligible foreground target window is available.
8. The system MUST provide user-visible feedback for click invocation outcome: success, failure, or cancelled.
9. The system MUST log click invocations and outcomes, including trigger source, action identifier, active platform profile, resolved click position, target window identifier, and final outcome status.
10. The system MUST prevent duplicate execution for the same action identifier and same foreground window context within a 1000 ms window.
11. The system SHOULD support adding new click action identifiers through configuration without requiring code changes to the invocation contract.
12. The system MAY support separate trigger mappings per platform profile.

## Non-Functional Requirements

- Initial visible feedback for a click invocation MUST appear within 500 ms from trigger at p95 under normal operating conditions.
- Click execution handling MUST ensure a failed click invocation does not block future invocations.
- Voice-triggered and keyboard-triggered click actions MUST follow the same validation, deduplication, and logging rules.
- Behavior MUST be consistent across supported desktop platforms when equivalent permissions are granted.

## Acceptance Criteria

- [ ] A configured voice command can trigger a configured click action on the foreground window.
- [ ] A configured keyboard shortcut can trigger the same configured click action on the foreground window.
- [ ] The click position used for execution comes from the active platform profile configuration.
- [ ] If the requested click action position is missing in the active profile, execution is rejected with an actionable error.
- [ ] If no valid foreground target window is available, execution is rejected with an actionable error.
- [ ] Repeated triggers of the same click action for the same foreground window within 1000 ms execute at most once.
- [ ] Each invocation produces visible success, failure, or cancelled feedback.
- [ ] Logs include trigger source, action identifier, active platform profile, click position, target window identifier, and final outcome.
- [ ] A failed click invocation does not prevent a subsequent invocation from executing.
- [ ] Initial visible feedback appears within 500 ms at p95 under normal operating conditions.

## Notes / Open Questions

- Clarify whether configured click positions are absolute screen coordinates, window-relative coordinates, or normalized coordinates.
- Clarify whether single-click and double-click are both required in this phase.
- Clarify whether left-click only is required, or whether right-click and middle-click are in scope.
