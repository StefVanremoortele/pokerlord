# Configuration Builder (Architecture)

## Goals
- Enable users to build and maintain per-platform command mappings without manual file edits.
- Provide validation so voice commands never map to ambiguous or unsafe actions.

## Core Screens / Flows
1) Profile Manager
- Create/duplicate/delete profiles
- Select active profile per platform

2) Platform Profile Editor
- Window identification rules editor
- Target selection policy editor

3) Command Mapping Editor
- Pick a CommandIntent (from a controlled catalog)
- Define parameter bindings (if any)
- Assign an action template:
  - keystroke sequence
  - window operation
- Preview: show resulting ActionPlan structure

4) Diagnostics
- Show discovered candidate windows per platform (read-only)
- Test resolution logic (simulation only: resolve targets + show planned actions; no real dispatch)
- Show last recognized text and last planned action (audit trail)

## Validation Rules (examples)
- A CommandIntent must map to exactly one ActionTemplate in an active profile context.
- A profile must contain at least one valid window identification rule.
- Keystroke sequences must be well-formed (token-valid) and non-empty.
- Conflicting target policies must be rejected (deterministic resolution required).