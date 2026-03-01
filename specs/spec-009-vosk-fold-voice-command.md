# Spec 009: Vosk Fold Voice Command

## Goal

Allow the system to recognize the spoken word "fold" using the provided local Vosk model and route the mapped command to the action planner so users can trigger a fold action through live microphone voice input.

## Non-Goals

- This spec does not add recognition for words other than "fold".
- This spec does not define wake-word behavior, push-to-talk UX, or microphone device selection UX.
- This spec does not define cloud speech providers or network-based speech processing.
- This spec does not define full natural-language parsing.

## User Stories

- As a user, I want to say "fold" so I can trigger a fold action hands-free.
- As a user, I want voice command behavior to be predictable so accidental words do not trigger actions.
- As an operator, I want the recognized word-to-command mapping controlled in config so behavior can be adjusted without code changes.

## Functional Requirements

1. The system MUST support offline speech recognition using the provided Vosk model located in the configured model path.
2. The system MUST allow enabling or disabling voice recognition through configuration.
3. The system MUST allow configuring keyword-to-command mappings through `voice.keyword_map` in configuration.
4. The system MUST support an initial mapping where the keyword `fold` maps to the configured fold command identifier through `voice.keyword_map`.
5. The system MUST continuously process microphone input while voice recognition is enabled.
6. The system MUST trigger a command only from finalized recognition results.
7. The system MUST trigger a command only when finalized recognizer output matches the configured keyword exactly after normalization.
8. The system MUST normalize recognized text and configured keywords using the same deterministic rules before matching: trim leading and trailing whitespace, convert to lowercase, collapse repeated internal whitespace to single spaces, and strip punctuation.
9. The system MUST dispatch at most one command for a single utterance-level keyword match, even if duplicate finalized recognition outputs are emitted.
10. The system MUST route a matched command to the action planner through the same command invocation pathway used by other command sources.
11. The system MUST ignore non-matching recognition results and MUST NOT invoke the action planner for those results.
12. The system MUST log voice recognition lifecycle events and command dispatch outcomes, including at minimum recognizer start, recognizer stop, recognized text, match/no-match result, dispatched command identifier, and dispatch outcome.
13. The system MUST fail safely when model loading, microphone initialization, or keyword map validation fails by disabling the voice subsystem and surfacing an actionable error message.
14. If microphone permission is denied at runtime, the system MUST disable voice-triggered command dispatch until application restart and MUST surface an actionable error message.
15. The system MUST apply voice configuration changes at application startup only.
16. The system MUST support both absolute and relative configured model paths. Relative model paths MUST resolve from the application root.
17. The system SHOULD allow future expansion to additional keyword mappings without requiring changes to this behavior contract.

## Non-Functional Requirements

- Voice-triggered command dispatch for a matched keyword MUST begin within 1000 ms from finalized recognition timestamp to action-planner dispatch enqueue timestamp at p95 under normal operating conditions.
- The recognition pipeline MUST continue running after non-fatal recognition errors.
- Startup failure in the voice recognition component MUST NOT block startup of non-voice application features.
- This spec MUST target Windows desktop environments only.
- The latency requirement MUST be verified using an automated test harness.

## Acceptance Criteria

- [ ] With voice recognition enabled and the configured Vosk model available, saying "fold" through a live microphone results in exactly one dispatch of the configured fold command to the action planner.
- [ ] Recognition results that do not exactly match the configured keyword do not dispatch any command.
- [ ] Disabling voice recognition in configuration prevents all voice-triggered command dispatch.
- [ ] Missing or invalid model configuration disables the voice subsystem and surfaces an actionable error.
- [ ] Missing or invalid `voice.keyword_map` configuration disables the voice subsystem and surfaces an actionable error.
- [ ] Runtime microphone permission denial disables voice-triggered dispatch until restart and surfaces an actionable error.
- [ ] Recognition and dispatch events are logged with recognized text, match/no-match, command identifier when dispatched, and final dispatch outcome.
- [ ] Voice configuration changes apply only after application restart.
- [ ] Relative configured model paths resolve from the application root.
- [ ] A matched keyword dispatch begins within 1000 ms at p95 under normal operating conditions when measured from finalized recognition timestamp to action-planner dispatch enqueue timestamp using an automated test harness.

## Notes / Open Questions

- None.
