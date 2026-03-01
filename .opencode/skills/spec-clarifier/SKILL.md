---
name: spec-clarifier
description: Review specification files for ambiguity and ask targeted clarification questions
license: MIT
compatibility: opencode
metadata:
  audience: maintainers
  workflow: github
---

## What I do

- Read a specification file (or draft) and identify unclear, ambiguous, missing, or conflicting parts
- Ask a focused set of clarification questions
- Propose crisp rewrite options using MUST/SHOULD/MAY language
- Detect scope creep, hidden assumptions, and undefined terms
- Confirm acceptance criteria are objectively verifiable
- I ask interactive prompt-style questions to refine the current spec

---

## How I review specs

I scan for:

- **Ambiguity**: vague terms (e.g., “fast”, “simple”, “support”, “should work”)
- **Missing definitions**: undefined nouns (e.g., “platform”, “window”, “table”, “profile”)
- **Incomplete inputs/outputs**: what triggers behavior, what is produced, what errors exist
- **Conflicting requirements**: statements that cannot both be true
- **Non-verifiable acceptance criteria**: anything that can’t be checked objectively
- **Unstated constraints**: OS/version, performance, UX expectations, safety boundaries
- **Edge cases**: failure modes, invalid states, partial success, recovery behavior

---

## Output format

### 1) Clarification Questions (primary output)
I ask questions grouped by section:

- Goal / scope
- Functional requirements
- Non-functional requirements
- Acceptance criteria
- Edge cases / error handling
- Configuration / compatibility (if applicable)

Rules:
- Questions are **short**, **answerable**, and **non-leading**
- Prefer multiple-choice or bounded options when possible
- Avoid asking more than necessary; prioritize highest-risk ambiguities first

### 2) Suggested rewrites (secondary output)
After each question (or question group), I provide 1–3 rewrite candidates that:
- Replace vague language with precise constraints
- Keep the spec implementation-agnostic
- Preserve your original intent as much as possible

---

## Questioning rules

- If a sentence could be implemented in multiple reasonable ways, I must ask.
- If acceptance criteria do not uniquely define “done”, I must ask.
- If terminology is introduced without definition, I must ask.
- If the spec mixes requirements with implementation, I flag and suggest neutral wording.

---

## When to use me

Use this when:

- A spec draft exists and you want it tightened before implementation
- You want to reduce back-and-forth during coding
- You want the spec to be verifiable and unambiguous

---

## What I need

Provide either:
- The spec number (so I can locate it in `specs/`), or
- The spec file content pasted into the chat

If the spec is not found or multiple candidates match, I will ask which file to review.