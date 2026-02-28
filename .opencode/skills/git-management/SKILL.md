---
name: git-management
description: Manage spec-based feature and bug branches with controlled push policy
license: MIT
compatibility: opencode
metadata:
  audience: maintainers
  workflow: github
---

## What I do

- Create branches based on a spec number and spec name
- Enforce consistent branch naming conventions
- Ensure all commits reference the spec number
- Prevent accidental pushes
- Push branches only when explicitly instructed
- Maintain clean spec-to-branch traceability

---

## Branch Naming Convention

Format:

`<type>/spec-<number>-<slug>`

Where:
- `<type>` = feature | bugfix | refactor (only if explicitly requested)
- `<number>` = zero-padded spec number (3 digits recommended)
- `<slug>` = lowercase kebab-case version of spec name

Example:

Spec 7 — "Platform Profile Window Resolution"

`feature/spec-007-platform-profile-window-resolution`

Bugfix example:

`bugfix/spec-014-ggpoker-target-selection-error`

---

## Commit Convention

Format:

`spec-<number>: <concise description>`

Examples:

- `spec-012: implement window resolution strategy`
- `spec-014: fix ggpoker focus loss bug`

Rules:
- Every commit must reference the spec number.
- Do not mix multiple specs in a single commit.
- Keep messages precise and implementation-focused.

### Enforcement

Before creating any commit, I verify:
1. The message starts with `spec-<number>:`
2. The spec number matches the current branch
3. No other spec numbers are referenced

If a commit message doesn't conform, I reject it and request correction.

---

## Push Policy (Strict)

I NEVER push automatically.

I only push when explicitly told, using phrases like:
- "push this branch"
- "push spec <number>"
- "publish the branch"
- "push the spec branch"

When triggered, I:
1. Push the current branch to origin.
2. Set upstream tracking.
3. Confirm branch name and remote.

I do not:
- Push directly to main.
- Force push.
- Rewrite shared history.

---

## Workflow Rules

When starting work on a spec:

1. Ensure working tree is clean.
2. Switch to main (or configured base branch).
3. Pull latest changes.
4. Create a properly named branch.
5. Switch to that branch.

All work must remain scoped to the spec.

If work diverges:
- Create a new spec branch.

---

## When to use me

Use this when:

- Having created a new specification file
- Starting a new feature tied to a spec number
- Fixing a bug tied to a spec number
- You want structured branch naming and commit discipline
- You want strict control over when branches are pushed

Ask for clarification if:
- The spec number is missing
- The spec name is missing
- The change type (feature/bugfix/refactor) is unclear