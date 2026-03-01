# Spec 011: Recognized Voice Command Overlay Bubble

## Goal

Provide a small on-screen overlay bubble that displays the most recently recognized spoken voice command so users can immediately confirm what the system heard and understand whether command recognition is working as expected.

## Non-Goals

- This spec does not define changes to voice recognition models or accuracy tuning.
- This spec does not define a full command history panel.
- This spec does not define long-term storage or analytics of recognized speech.
- This spec does not define visual redesign of unrelated UI surfaces.
- This spec does not define phrase redaction or status-only privacy display modes.

## User Stories

- As a voice-command user, I want to see the recognized phrase so I can confirm it matches what I said.
- As a user, I want the overlay to appear briefly and then clear so it does not obstruct my workflow.
- As a user, I want clear feedback when recognition fails so I can retry quickly.

## Functional Requirements

1. The system MUST display an overlay bubble when a spoken phrase is recognized.
2. The system MUST display final recognition results only.
3. The system MUST show the recognized phrase text in the overlay bubble.
4. The system MUST display recognized text for any final recognized phrase, whether matched or unmatched.
5. The system MUST classify each final recognized phrase as `matched` or `unmatched` based on normalized exact phrase mapping that is case-insensitive and punctuation-insensitive.
6. The system MUST automatically hide or clear the overlay bubble after a configurable duration in the range 1 to 10 seconds.
7. The system MUST update the same overlay bubble for subsequent recognition events instead of creating unbounded stacked bubbles.
8. The system MUST refresh the overlay visibility timer when a new recognition event updates the bubble.
7. The system MUST allow users to enable or disable the overlay bubble behavior.
8. The system MUST preserve core command execution behavior regardless of whether the overlay is enabled.
9. The system MUST ensure overlay presentation does not capture focus from the active target window.
10. The system MUST allow configuring overlay position from a defined set of positions.
11. The default overlay position MUST be top-center.
12. On multi-monitor setups, the overlay MUST render on the display containing the active target window.
13. The system SHOULD allow configuring overlay text size for readability.
14. The system MAY include a visual distinction between successful command matches and unmatched phrases.

## Non-Functional Requirements

- Overlay feedback MUST appear within 300 ms of receipt of a final recognition event at p95 under normal operating conditions.
- Rendering the overlay MUST NOT block command handling or input processing.
- Overlay behavior MUST be consistent across supported desktop platforms when equivalent display permissions are available.
- Overlay text MUST remain legible at common desktop scaling levels.

## Acceptance Criteria

- [ ] When a phrase is recognized, one overlay bubble appears with the recognized text.
- [ ] Partial (intermediate) recognition results are not displayed.
- [ ] If the phrase maps to a known command, the overlay indicates a matched command state.
- [ ] If the phrase does not map to a known command, the overlay indicates an unmatched state.
- [ ] Phrase-to-command matching uses normalized exact matching that is case-insensitive and punctuation-insensitive.
- [ ] The overlay automatically hides or clears after the configured duration, and accepted values are within 1 to 10 seconds.
- [ ] Repeated recognition events reuse and update one overlay surface rather than creating unlimited new surfaces.
- [ ] A new recognition event refreshes the overlay visibility timer.
- [ ] Disabling the overlay stops visual display while voice commands continue to function.
- [ ] Overlay presentation does not move focus away from the active window.
- [ ] The default overlay position is top-center.
- [ ] On multi-monitor setups, the overlay appears on the display containing the active target window.
- [ ] Overlay feedback appears within 300 ms at p95 under normal operating conditions.

## Notes / Open Questions

- None.
