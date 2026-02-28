---
name: spec-author
description: Create and maintain numbered specification files with consistent structure and slugs
license: MIT
compatibility: opencode
metadata:
  audience: maintainers
  workflow: github
---

## What I do

- Create new numbered specification files in the `specs/` folder
- Generate a consistent spec template (purpose, scope, requirements, acceptance criteria)
- Produce a filename slug from the spec name
- Keep specs concise, actionable, and implementation-agnostic
- Update existing specs when you request changes

---

## Spec File Rules

### Location
- Specs live in: `specs/`

### Filename Format
`spec-<number>-<slug>.md`

Where:
- `<number>` is zero-padded to 3 digits (e.g., 007)
- `<slug>` is lowercase kebab-case derived from the spec name

Example:
- Spec 7 — "Platform Profile Window Resolution"
- `spec-007-platform-profile-window-resolution.md`

### Slug Rules
- Lowercase
- Words separated by single hyphens
- Strip punctuation
- No leading/trailing hyphens
- No consecutive `--`

---

## Spec Template (Required Sections)

Each spec must include:

1. **Title**
   - `# Spec <number>: <Spec Name>`

2. **Goal**
   - What success looks like in one paragraph.

3. **Non-Goals**
   - Explicitly state what is out of scope.

4. **User Stories**
   - Short bullet list (optional if not applicable).

5. **Functional Requirements**
   - Numbered, testable statements written as “The system MUST…”.

6. **Non-Functional Requirements**
   - Constraints: performance, reliability, UX, compatibility.

7. **Acceptance Criteria**
   - Concrete checklist; each item is verifiable.

8. **Notes / Open Questions**
   - Anything unresolved that blocks implementation.

---

## Writing Style Rules

- Be implementation-agnostic (no library choices, no code).
- Use MUST/SHOULD/MAY language consistently:
  - MUST = required
  - SHOULD = strongly preferred
  - MAY = optional
- Prefer short sentences and bullet lists.
- Avoid ambiguous words like “simple”, “fast”, “robust” unless measurable.

---

## When to use me

Use this when:

- You want to define a new feature or bugfix as a specification
- You want to refine an existing spec for clarity and completeness
- You want consistent slugs and numbering aligned with repo conventions

Ask clarifying questions if:
- The spec number is missing
- The spec name is missing
- The intended behavior is ambiguous
- There are conflicting requirements

---

## What I need from you

To create a new spec, provide at minimum:
- Spec number
- Spec name
- A brief description of the change

If you also provide constraints, target users, or examples, I will incorporate them.