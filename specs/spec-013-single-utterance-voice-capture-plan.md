# Spec 013: Single-Utterance Voice Capture — Implementation Plan

## 1) Summary

This plan implements application-level utterance boundary detection so that a single short spoken command (one or two words) is finalized and delivered to the command-matching pipeline within 300 ms of the speaker stopping. The current system delegates end-of-speech detection entirely to the speech recognizer's internal logic, which often accumulates multiple words before finalizing. The changes add a configurable silence threshold, reduce audio capture granularity for finer temporal resolution, and implement forced finalization when the silence threshold is exceeded. All existing Spec 009 behavior (keyword matching, normalization, deduplication, dispatch, logging, error handling) must remain intact.

## 2) Milestones

### M1 — Configuration: silence threshold

- **Goal**: Add a configurable silence-threshold value to the voice configuration so the utterance boundary duration is changeable without code modifications.
- **Exit criteria**: `voice.silence_threshold_ms` is present in default config, merged into user config on load, and readable at voice-subsystem startup.
- **Dependencies**: None.

### M2 — Audio capture resolution

- **Goal**: Reduce the audio capture block size so the decode loop can react to silence within a timeframe consistent with the 300 ms latency target.
- **Exit criteria**: Audio frames are delivered at a granularity that allows detecting 300 ms of silence within the required tolerance. Existing capture behavior (queueing, overflow, start/stop lifecycle) is preserved.
- **Dependencies**: None.

### M3 — Utterance boundary detection and forced finalization

- **Goal**: Detect when the speaker has stopped (silence following speech) and force-finalize the recognition result instead of waiting for the recognizer's internal end-of-speech logic.
- **Exit criteria**: A single spoken word produces exactly one finalized result containing only that word, delivered within 300 ms of the speaker ceasing. The recognizer resets for the next utterance after each forced finalization.
- **Dependencies**: M1, M2.

### M4 — Logging and end-to-end validation

- **Goal**: Add timestamped log entries that allow verifying end-of-speech-to-finalization latency and confirming correct single-utterance behavior.
- **Exit criteria**: Log output includes speech-activity transitions and forced-finalization timing. Manual smoke test confirms single-word capture and latency target.
- **Dependencies**: M3.

## 3) Task List

### M1-T1: Add `silence_threshold_ms` to DEFAULT_CONFIG

- **Description**: Add `voice.silence_threshold_ms` with a default value (≤ 300) to the default configuration dictionary.
- **Inputs**: Current `DEFAULT_CONFIG` in `src/config/store.py`.
- **Outputs**: Updated default config with `silence_threshold_ms` key under `voice`.
- **Files**: `src/config/store.py`
- **Done criteria**: `DEFAULT_CONFIG["voice"]["silence_threshold_ms"]` exists and has an integer value ≤ 300.
- **Notes**: The deep-merge logic in `ConfigStore.load()` will automatically surface the new key into existing user configs. No changes to merge logic needed.

### M1-T2: Pass silence threshold to VoiceRuntime

- **Description**: Read `voice.silence_threshold_ms` from the loaded config during voice-subsystem startup and pass it to `VoiceRuntime` as a constructor parameter.
- **Inputs**: Loaded config dict in `src/main.py`, `VoiceRuntime.__init__` signature.
- **Outputs**: `VoiceRuntime` receives the silence threshold value.
- **Files**: `src/main.py`, `src/voice/runtime.py`
- **Done criteria**: `VoiceRuntime` constructor accepts a `silence_threshold_ms` parameter and stores it. `src/main.py` reads the value from config and passes it at construction.
- **Notes**: Apply a sensible floor/ceiling clamp (e.g., 50–500 ms) to guard against misconfiguration.

### M2-T1: Reduce audio capture block size

- **Description**: Decrease the `blocksize` parameter in `MicrophoneAudioCapture` to produce smaller audio frames, giving the decode loop finer temporal resolution for silence detection.
- **Inputs**: Current `blocksize=4000` (250 ms at 16 kHz).
- **Outputs**: A smaller block size that allows detecting silence boundaries within the latency budget. The queue `maxsize` may need proportional adjustment to maintain the same buffering window.
- **Files**: `src/voice/audio_capture.py`
- **Done criteria**: Audio frames are delivered at a granularity where the decode loop can detect ≤ 300 ms of silence. Queue behavior (overflow drop, start/stop) remains unchanged.
- **Risks**: Smaller blocks mean more callbacks per second. Verify that CPU overhead from the increased callback rate does not violate the 60 fps non-functional requirement.

### M3-T1: Expose partial-result and forced-finalization capability in the decoder

- **Description**: Extend the speech decoder to support querying intermediate recognition state (whether speech content has been partially recognized) and to support forced finalization that returns whatever has been recognized so far and resets for the next utterance.
- **Inputs**: Current `VoskSpeechDecoder.accept_audio()` API.
- **Outputs**: The decoder can report whether it has pending speech content and can be instructed to finalize immediately.
- **Files**: `src/voice/speech_decoder.py`
- **Done criteria**: The decoder exposes a way to (a) check if speech content is pending and (b) force-finalize and return a `FinalRecognition` with the pending content, then reset state.
- **Notes**: The existing `accept_audio()` path (where the recognizer naturally returns a final result) must continue to work unchanged.

### M3-T2: Implement silence-based utterance boundary detection in the runtime loop

- **Description**: Modify the voice runtime decode loop to track speech activity. When the decoder has pending speech content and subsequent audio frames contain no new speech for longer than the configured silence threshold, trigger a forced finalization instead of waiting for the recognizer's natural end-of-speech.
- **Inputs**: Silence threshold from M1-T2, partial-result state from M3-T1, audio frame timestamps from capture.
- **Outputs**: The runtime loop detects silence boundaries and forces finalization within the configured threshold.
- **Files**: `src/voice/runtime.py`
- **Done criteria**: Speaking a single word followed by silence produces a forced finalization within `silence_threshold_ms` of the silence onset. The result is delivered via the existing `on_final` callback. Two separate utterances produce two independent results.
- **Risks**: If the silence threshold is too short, natural mid-word pauses may cause premature finalization. The Notes section of the spec allows adjusting the default up to 500 ms if this occurs.

### M3-T3: Reset recognizer state after forced finalization

- **Description**: After a forced finalization, ensure the recognizer's internal state is fully reset so the next utterance is processed independently and prior audio does not contaminate the next result.
- **Inputs**: Forced finalization from M3-T1.
- **Outputs**: Clean recognizer state ready for the next utterance.
- **Files**: `src/voice/speech_decoder.py`
- **Done criteria**: After forced finalization, subsequent speech produces a fresh recognition result with no carryover text from the previous utterance.
- **Notes**: Verify that the recognizer's reset mechanism does not introduce audible gaps or dropped frames.

### M4-T1: Add timing log entries for latency verification

- **Description**: Log timestamped entries at key points in the pipeline: (a) when speech activity is first detected, (b) when silence onset is detected, (c) when forced finalization occurs, and (d) the elapsed time from silence onset to finalized result delivery.
- **Inputs**: Existing logging patterns in `speech_decoder.py`, `runtime.py`, `main.py`.
- **Outputs**: Log lines that allow computing end-of-speech-to-finalization latency from log output.
- **Files**: `src/voice/runtime.py`, `src/voice/speech_decoder.py`
- **Done criteria**: Running the application and speaking a single word produces log output showing silence-onset and finalization timestamps, with computed delta.

### M4-T2: Manual smoke validation

- **Description**: Perform manual validation by speaking single words and observing behavior.
- **Inputs**: Running application with voice enabled.
- **Outputs**: Confirmation of correct behavior documented in this task's done criteria.
- **Files**: None (runtime validation only).
- **Done criteria**:
  - Saying "fold" produces exactly one finalized result containing only "fold".
  - Saying "fold" twice with a pause produces two independent results.
  - Log output shows end-of-speech-to-finalization delta ≤ 300 ms.
  - The overlay displays the correct matched state.
  - No visible frame rate degradation during idle listening.
  - Changing `voice.silence_threshold_ms` in config and restarting changes finalization timing.

## 4) Edge Cases & Failure Modes

| Edge Case | Expected Behavior | Handled In |
|---|---|---|
| User speaks a very short word (< 200 ms duration) | Word is still captured in partial results before silence detection triggers finalization. | M3-T1, M3-T2 |
| User pauses mid-word (e.g., hesitation) | If pause < silence threshold, word is not prematurely split. If pause ≥ threshold, partial content is finalized (acceptable trade-off per spec Notes). | M3-T2 |
| Continuous background noise (no clear silence) | Silence detection never triggers; recognizer falls back to its natural end-of-speech logic (existing Spec 009 behavior). | M3-T2 |
| `silence_threshold_ms` set to an extreme low value (e.g., 10 ms) | Clamped to a sensible floor to prevent constant premature finalization. | M1-T2 |
| `silence_threshold_ms` set to an extreme high value (e.g., 5000 ms) | Clamped to a sensible ceiling so behavior does not regress to pre-change latency. | M1-T2 |
| `silence_threshold_ms` missing from user config | Deep-merge supplies the default value. | M1-T1 (existing ConfigStore merge logic) |
| Recognizer has no pending speech content during silence | No forced finalization occurs; silence is ignored until speech begins. | M3-T2 |
| Forced finalization returns empty text | Result is discarded (existing empty-text guard in decoder). | M3-T1 |
| Microphone disconnects mid-utterance | Existing `is_active()` check raises `RuntimeError`, disabling voice dispatch (Spec 009 behavior preserved). | `runtime.py` (existing) |

## 5) Validation Checks (No Tests)

1. **Single-word capture**: Say "fold" once. Observe log output: exactly one `voice_recognized` entry containing only "fold", no trailing words.
2. **Latency check**: Inspect log delta between `voice_silence_onset` and `voice_recognition_final_received`. Confirm ≤ 300 ms.
3. **Independent utterances**: Say "fold", pause 2 seconds, say "fold" again. Observe two separate `voice_recognized` log entries and two overlay displays.
4. **No false finalization during silence**: Remain silent for 10 seconds. Confirm no spurious `voice_recognized` log entries.
5. **Config change**: Set `voice.silence_threshold_ms` to 500 in `data/config.json`, restart. Observe increased delay before finalization in logs.
6. **Frame rate**: During idle listening (no speech), confirm the application UI remains responsive and overlay animations are smooth.
7. **Spec 009 regression**: With the changes in place, say "fold" and confirm the fold command is dispatched exactly once to the action planner (check `voice_dispatch` log entry).
8. **Background noise**: With moderate ambient noise, say "fold". Confirm the word is still recognized and finalized correctly (no accuracy regression).
