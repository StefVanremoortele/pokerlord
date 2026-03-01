# Spec 013: Single-Utterance Voice Capture

## Goal

Reduce voice recognition latency so that a single short utterance (one or two words) is finalized and delivered to the command-matching pipeline within 300 ms of the speaker stopping, instead of the current behavior where the recognizer accumulates multiple words or waits for an extended silence before producing a final result.

## Non-Goals

- This spec does not add new voice commands or modify the keyword map.
- This spec does not introduce push-to-talk, wake-word, or manual recording start/stop.
- This spec does not change how matched commands are dispatched to the action planner.
- This spec does not mandate a specific speech recognition engine or library.
- This spec does not address microphone device selection or audio quality tuning.

## User Stories

- As a user, I want the system to recognize my spoken command immediately after I finish saying it so that the corresponding action executes without a perceptible delay.
- As a user, I want to say a single word and have only that word recognized, rather than the system waiting and capturing additional speech.

## Functional Requirements

1. The system MUST treat a silence period following speech as an utterance boundary and finalize the recognition result without waiting for additional speech.
2. The silence duration that triggers an utterance boundary MUST be configurable and MUST default to no more than 300 ms.
3. The system MUST produce a finalized recognition result within 300 ms of the speaker ceasing vocalization, measured from end-of-speech to the recognition result being available to the command-matching pipeline.
4. The system MUST NOT accumulate words across distinct utterances separated by silence into a single recognition result.
5. The system MUST correctly finalize utterances of one or two words.
6. The system MUST reset the recognition state after each finalized result so the next utterance is processed independently.
7. The system MUST NOT degrade recognition accuracy for single-word utterances compared to current behavior.
8. All existing functional requirements from Spec 009 (keyword matching, normalization, deduplication, dispatch, logging, error handling) MUST remain satisfied.

## Non-Functional Requirements

- End-of-speech to finalized-result latency MUST be under 300 ms at p95 under normal operating conditions on the target platform.
- The recognition pipeline MUST NOT introduce additional CPU usage that causes the host application to drop below 60 fps during idle listening (no speech).
- The silence-threshold configuration MUST be changeable without code modifications.
- This spec targets Windows desktop environments only.

## Acceptance Criteria

- [ ] Saying a single word (e.g., "fold") produces exactly one finalized recognition result containing only that word, with no trailing words or fragments.
- [ ] The finalized result is available to the command-matching pipeline within 300 ms of the speaker stopping, verified by timestamped log entries or an automated test harness.
- [ ] Saying two separate single-word utterances with a pause between them produces two independent finalized results, not one combined result.
- [ ] Changing the silence-threshold configuration value changes how quickly the system finalizes after silence, without code changes.
- [ ] Recognition accuracy for the keyword "fold" is not degraded compared to current behavior.
- [ ] The host application maintains at least 60 fps during idle listening with no active speech.
- [ ] All Spec 009 acceptance criteria continue to pass.

## Notes / Open Questions

- The 300 ms target is aggressive; implementation may need to balance between responsiveness and false-positive utterance boundaries (e.g., natural mid-word pauses). If testing reveals that 300 ms causes premature finalization, the default threshold MAY be adjusted upward with documented justification, but MUST NOT exceed 500 ms.
- The existing Spec 009 latency requirement (1000 ms from finalized recognition to dispatch) is separate from this spec's end-of-speech-to-finalization latency. Both requirements apply independently.
