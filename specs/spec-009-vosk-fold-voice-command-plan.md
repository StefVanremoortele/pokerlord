# Implementation Plan for Spec 009: Vosk Fold Voice Command

## 1) Summary

Implement a Windows-only voice-command path that uses the configured local Vosk model to recognize the keyword `fold` from live microphone input and dispatch the mapped command to the existing action planner pipeline. The flow must process finalized recognition results only, apply deterministic normalization (trim, lowercase, collapse whitespace, strip punctuation), enforce at-most-once dispatch per utterance-level match, and fail closed when voice config/model/microphone initialization is invalid. Configuration is startup-only and keyword mapping is sourced from `voice.keyword_map`.

## 2) Milestones

### Milestone 1: Voice Configuration Contract and Validation

- **Goal:** Define and validate the voice config contract (`enabled`, model path, `voice.keyword_map`) at startup.
- **Exit criteria:** Invalid or missing required voice config disables the voice subsystem with actionable error state; valid config loads successfully.
- **Dependencies:** None.

### Milestone 2: Audio + Recognition Pipeline (Final Results)

- **Goal:** Start microphone capture and Vosk decoding pipeline and emit finalized recognized text events.
- **Exit criteria:** Voice pipeline can start/stop cleanly; finalized text events are produced and logged; non-fatal runtime errors do not terminate non-voice app features.
- **Dependencies:** M1.

### Milestone 3: Keyword Matching and Action Planner Dispatch

- **Goal:** Match finalized recognized text to configured keywords and route matches through existing planner/dispatcher path.
- **Exit criteria:** Saying `fold` dispatches exactly one mapped command per utterance-level match; non-matches do not dispatch.
- **Dependencies:** M2.

### Milestone 4: Failure Handling and Lifecycle Controls

- **Goal:** Enforce fail-closed behavior for startup/runtime failures, including microphone permission denial handling.
- **Exit criteria:** Model/config/init failures disable voice subsystem; runtime mic permission denial disables voice-triggered dispatch until app restart; lifecycle events are logged.
- **Dependencies:** M2, M3.

### Milestone 5: Observability and Performance Validation

- **Goal:** Add required logs and verify p95 dispatch-start latency via automated harness.
- **Exit criteria:** Required recognition/dispatch logs exist; p95 from final recognition timestamp to planner dispatch enqueue is <= 1000 ms under normal conditions.
- **Dependencies:** M3, M4.

## 3) Task List (ordered)

### M1-T1: Add default voice config schema and startup validation

- **Description:** Extend config defaults/schema to include voice enable flag, model path, and `voice.keyword_map`; validate required fields and data types at startup.
- **Inputs / Outputs:** Input: current `ConfigStore` behavior. Output: validated voice config object or explicit disabled/error state.
- **Files/modules expected to change:** `src/config/store.py`, `data/config.json` (default shape docs/examples if tracked).
- **Done criteria:** Missing/invalid model path or keyword map triggers actionable startup error and voice subsystem remains disabled.

### M1-T2: Resolve model path policy (absolute + relative)

- **Description:** Implement model path resolution so absolute paths are used as-is and relative paths resolve from application root.
- **Inputs / Outputs:** Input: configured model path string. Output: resolved filesystem path or validation error.
- **Files/modules expected to change:** `src/config/store.py`, `src/main.py` (startup wiring), `src/voice/speech_decoder.py`.
- **Done criteria:** Resolved path is deterministic; unresolved path is rejected with actionable error.

### M2-T1: Implement microphone capture lifecycle

- **Description:** Build start/stop capture flow and feed audio frames to the decoder pipeline while voice is enabled.
- **Inputs / Outputs:** Input: enabled voice config and runtime process lifecycle. Output: running capture loop with clean shutdown.
- **Files/modules expected to change:** `src/voice/audio_capture.py`, `src/main.py`.
- **Done criteria:** Capture starts when enabled, stops on app shutdown, and logs lifecycle transitions.

### M2-T2: Implement Vosk decoder finalized-text event output

- **Description:** Implement decoder integration for the configured model and expose finalized recognition outputs.
- **Inputs / Outputs:** Input: audio frames + resolved model path. Output: finalized recognized text events and decoder lifecycle logs.
- **Files/modules expected to change:** `src/voice/speech_decoder.py`, `src/main.py`.
- **Done criteria:** Finalized recognition text can be consumed downstream; recognizer start/stop events are logged.

### M3-T1: Implement normalization contract for matching

- **Description:** Apply shared normalization for configured keywords and recognized text: trim, lowercase, collapse internal whitespace, strip punctuation.
- **Inputs / Outputs:** Input: raw recognized text and raw keyword map keys. Output: normalized forms for exact-equality matching.
- **Files/modules expected to change:** `src/commands/controller.py` (or dedicated normalization utility), `src/voice/speech_decoder.py` (event shape).
- **Done criteria:** Matching behavior is deterministic and consistent for both config and recognition inputs.

### M3-T2: Match finalized text to `voice.keyword_map` and dispatch through planner

- **Description:** Route recognized keyword matches into the existing command intent/planning/dispatch pathway used by other command sources.
- **Inputs / Outputs:** Input: finalized recognized text, normalized keyword map, current app context. Output: planner dispatch attempt for matched keywords only.
- **Files/modules expected to change:** `src/main.py`, `src/commands/controller.py`, `src/actions/planner.py`.
- **Done criteria:** A matched `fold` utterance dispatches mapped command; non-matching utterances never dispatch.

### M3-T3: Enforce per-utterance dedupe for duplicate finalized outputs

- **Description:** Add at-most-once guard for a single utterance-level match when duplicate finalized recognition outputs occur.
- **Inputs / Outputs:** Input: finalized recognition event stream. Output: one dispatch per utterance-level match event.
- **Files/modules expected to change:** `src/main.py` (voice coordinator), `src/voice/speech_decoder.py` (utterance/result metadata if needed).
- **Done criteria:** Duplicate finalized outputs from one utterance do not trigger multiple dispatches.

### M4-T1: Fail-closed startup behavior for voice subsystem

- **Description:** On model load, microphone init, or keyword-map validation failure, disable voice subsystem and keep non-voice features running.
- **Inputs / Outputs:** Input: startup initialization failures. Output: voice disabled state + actionable error surfaced/logged.
- **Files/modules expected to change:** `src/main.py`, `src/app_state.py`, `src/voice/audio_capture.py`, `src/voice/speech_decoder.py`.
- **Done criteria:** Application starts with non-voice features available even when voice subsystem fails.

### M4-T2: Runtime microphone permission denial handling

- **Description:** Detect runtime microphone permission denial, disable voice-triggered dispatch, and hold disabled state until restart.
- **Inputs / Outputs:** Input: runtime capture errors indicating permission denial. Output: dispatch disabled + actionable error log/state.
- **Files/modules expected to change:** `src/voice/audio_capture.py`, `src/main.py`, `src/app_state.py`.
- **Done criteria:** After permission denial, voice dispatch does not resume until process restart.

### M5-T1: Add required structured logging fields

- **Description:** Emit logs for recognizer start/stop, recognized text, match/no-match, dispatched command ID, and dispatch outcome.
- **Inputs / Outputs:** Input: recognition lifecycle and dispatch lifecycle events. Output: traceable structured logs covering full voice-command flow.
- **Files/modules expected to change:** `src/voice/speech_decoder.py`, `src/main.py`, `src/commands/controller.py`.
- **Done criteria:** Logs contain all required fields for both matched and non-matched recognition outputs.

### M5-T2: Build automated latency harness for p95 requirement

- **Description:** Add a repeatable automated measurement path for time from finalized recognition timestamp to action-planner dispatch enqueue timestamp.
- **Inputs / Outputs:** Input: controlled recognition event runs. Output: p95 latency report for normal operating conditions.
- **Files/modules expected to change:** `scripts/` or `tools/` harness location, `src/main.py` (instrumentation hooks if needed).
- **Done criteria:** Harness run reports p95 <= 1000 ms or clearly identifies failure with measured values.

## 4) Edge Cases & Failure Modes

| Failure mode | Spec requirement | Where handled |
|---|---|---|
| `voice.keyword_map` missing or malformed | Disable voice subsystem and surface actionable error | Startup validation in config + app bootstrap (`src/config/store.py`, `src/main.py`) |
| Model path unresolved | Disable voice subsystem and surface actionable error | Path resolution + decoder init (`src/config/store.py`, `src/voice/speech_decoder.py`) |
| Microphone unavailable at startup | Disable voice subsystem; non-voice features continue | Voice init gate in bootstrap (`src/main.py`, `src/voice/audio_capture.py`) |
| Microphone permission denied at runtime | Disable voice dispatch until restart | Runtime capture error handler (`src/voice/audio_capture.py`, `src/main.py`) |
| Interim recognition contains keyword | No dispatch allowed | Finalized-result-only gate in voice coordinator |
| Duplicate finalized results for one utterance | At-most-once dispatch per utterance-level match | Dedupe guard in voice coordinator |
| Recognized text does not match configured keyword | No planner invocation | Exact-match gate after normalization |
| Non-fatal recognition error during runtime | Recognition pipeline remains available | Decoder error recovery path (`src/voice/speech_decoder.py`) |

## 5) Validation Checks (No Tests)

1. Start app on Windows with valid voice config and model path; verify recognizer start is logged and voice subsystem is enabled.
2. Speak `fold` once via live microphone; verify exactly one command dispatch is logged and routed through planner path.
3. Speak non-matching phrases; verify recognized text is logged with `no-match` and no dispatch occurs.
4. Trigger duplicate finalized output scenario for one utterance (debug/instrumented mode) and verify only one dispatch occurs.
5. Launch with invalid model path; verify voice subsystem is disabled with actionable error while tray/tiling features still run.
6. Launch with invalid or missing `voice.keyword_map`; verify voice subsystem is disabled with actionable error.
7. Revoke/deny microphone permission at runtime; verify voice dispatch is disabled until restart and error is logged.
8. Change voice config while app is running; verify behavior remains unchanged until restart.
9. Run automated latency harness and verify p95 from finalized recognition to planner dispatch enqueue is <= 1000 ms under normal operating conditions.
