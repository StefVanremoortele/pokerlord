# Implementation Plan for Spec 011: Recognized Voice Command Overlay Bubble

## 1) Summary

Implement an optional, single-instance overlay bubble that displays final recognized voice phrases and their match state (`matched` or `unmatched`) without affecting command execution behavior. The overlay must be non-activating, click-through, auto-hide after a configurable `1-10s` duration, default to top-center placement, and render on the display containing the active target window in multi-monitor setups. The plan keeps delivery incremental: config contract first, then UI surface, then voice-path wiring, then placement/latency observability.

## 2) Milestones

### Milestone 1: Overlay Configuration Contract and Event Shape

- **Goal:** Define overlay settings and a deterministic display-event contract for final recognition results.
- **Exit criteria:** Overlay settings load with valid defaults/bounds; every final recognition can produce a display event payload with phrase text and `matched|unmatched` state.
- **Dependencies:** None.

### Milestone 2: Overlay Bubble UI Lifecycle

- **Goal:** Deliver a singleton bubble widget that updates in place and auto-hides.
- **Exit criteria:** Exactly one overlay surface is reused, text/state updates are visible, hide timer refreshes on new events, and overlay does not capture focus.
- **Dependencies:** M1.

### Milestone 3: Voice Runtime Integration (No Behavior Change to Dispatch)

- **Goal:** Wire overlay updates into the finalized voice recognition path while preserving existing command dispatch behavior.
- **Exit criteria:** Final phrases always drive overlay updates when enabled; disabling overlay suppresses visuals only; matched/unmatched classification follows normalized exact mapping.
- **Dependencies:** M1, M2.

### Milestone 4: Multi-Monitor Placement and Operational Validation

- **Goal:** Ensure placement rules and latency observability satisfy acceptance constraints.
- **Exit criteria:** Default position is top-center, multi-monitor placement follows active-window display, and runtime logs support manual p95 verification for the 300 ms feedback objective.
- **Dependencies:** M3.

## 3) Task List (ordered)

### M1-T1: Add overlay settings to config defaults and bounds handling

- **Description:** Extend configuration with overlay settings (enabled flag, duration range, position, optional text size) and enforce valid duration range `1-10` seconds.
- **Inputs / Outputs:** Input: current config loading/merge behavior. Output: validated overlay settings object with fallback-safe defaults.
- **Files/modules expected to change:** `src/config/store.py`, `data/config.json` (default shape if persisted).
- **Done criteria:** App starts with deterministic defaults; invalid duration values are bounded or rejected with actionable logging.
- **Risks/notes:** Preserve backward compatibility for existing config files.

### M1-T2: Define recognition-to-overlay event payload

- **Description:** Introduce a lightweight payload for overlay rendering that carries final recognized phrase text, match state, and recognition timestamp.
- **Inputs / Outputs:** Input: final recognition event + command lookup outcome. Output: UI-ready payload emitted on main-thread-safe path.
- **Files/modules expected to change:** `src/main.py`.
- **Done criteria:** Every final recognition can produce one overlay payload when overlay is enabled.

### M2-T1: Implement singleton overlay bubble widget

- **Description:** Create overlay widget class that displays phrase text and outcome state and reuses one instance across events.
- **Inputs / Outputs:** Input: overlay payload updates. Output: visible bubble updates without stacking new surfaces.
- **Files/modules expected to change:** `src/gui/widgets/voice_command_overlay.py` (new), `src/gui/widgets/__init__.py` (if exports are used).
- **Done criteria:** One bubble instance persists and updates for repeated recognition events.

### M2-T2: Enforce non-activating, click-through overlay behavior

- **Description:** Apply window flags/attributes so overlay does not steal focus and does not intercept mouse input.
- **Inputs / Outputs:** Input: show/hide/update overlay actions. Output: overlay visibility changes with no focus transfer.
- **Files/modules expected to change:** `src/gui/widgets/voice_command_overlay.py`.
- **Done criteria:** Active window remains focused during overlay show/update/hide.
- **Risks/notes:** Windowing behavior can vary by platform permissions; fail-soft handling is required.

### M2-T3: Add auto-hide timer with refresh-on-update behavior

- **Description:** Implement duration-based hide/clear logic and reset timer whenever a new event updates the bubble.
- **Inputs / Outputs:** Input: configured duration + update events. Output: deterministic hide timing and timer refresh.
- **Files/modules expected to change:** `src/gui/widgets/voice_command_overlay.py`.
- **Done criteria:** Bubble hides after configured duration and extends visibility on each new event.

### M2-T4: Implement position options with top-center default

- **Description:** Support position from a defined set, with top-center as default.
- **Inputs / Outputs:** Input: configured position value. Output: anchored overlay geometry.
- **Files/modules expected to change:** `src/gui/widgets/voice_command_overlay.py`, `src/config/store.py` (if enum validation is centralized).
- **Done criteria:** Missing/invalid position resolves to top-center.

### M3-T1: Integrate overlay updates into finalized voice event handler

- **Description:** Update main voice-final handling so final phrases trigger overlay updates before/alongside command dispatch decisions.
- **Inputs / Outputs:** Input: `FinalRecognition` events. Output: overlay update call for each final phrase.
- **Files/modules expected to change:** `src/main.py`.
- **Done criteria:** Partial/intermediate recognition remains excluded; final phrases render when overlay enabled.

### M3-T2: Apply matched/unmatched classification using normalized exact mapping

- **Description:** Use existing normalization semantics (case-insensitive, punctuation-insensitive exact matching) to assign overlay state.
- **Inputs / Outputs:** Input: recognized text + keyword map. Output: deterministic `matched|unmatched` state.
- **Files/modules expected to change:** `src/main.py`, `src/commands/controller.py` (only if shared normalization access needs adjustment).
- **Done criteria:** Classification is consistent with current command phrase normalization behavior.

### M3-T3: Add enable/disable gating without dispatch impact

- **Description:** Gate overlay rendering by config while keeping voice matching and dispatch flow unchanged.
- **Inputs / Outputs:** Input: overlay enabled setting. Output: visual suppression when disabled, no change to command path.
- **Files/modules expected to change:** `src/main.py`, `src/config/store.py`.
- **Done criteria:** Disabling overlay removes bubble but voice command handling continues.

### M4-T1: Implement active-window-display targeting for multi-monitor

- **Description:** Resolve the display containing the active target window and render the bubble on that display.
- **Inputs / Outputs:** Input: active/foreground target window context + monitor geometry. Output: monitor-specific overlay placement.
- **Files/modules expected to change:** `src/gui/widgets/voice_command_overlay.py`, `src/windows/manager.py` or existing monitor helper usage in `src/windows/` modules.
- **Done criteria:** Overlay appears on the same display as the active target window.

### M4-T2: Add latency and lifecycle logs for manual p95 verification

- **Description:** Emit timestamps for recognition-event receipt and overlay render/update to support manual p95 calculation.
- **Inputs / Outputs:** Input: overlay update lifecycle events. Output: traceable logs for timing and outcome.
- **Files/modules expected to change:** `src/main.py`, `src/gui/widgets/voice_command_overlay.py`.
- **Done criteria:** Logs are sufficient to manually verify the 300 ms p95 feedback target under normal conditions.

### M4-T3: Document rollout configuration and operator steps

- **Description:** Document how to enable/disable overlay, set duration/position, and perform smoke validation.
- **Inputs / Outputs:** Input: final config keys and runtime behavior. Output: concise operational guidance.
- **Files/modules expected to change:** `README.md` and/or `docs/` location used by repo conventions.
- **Done criteria:** A user can safely enable overlay and confirm expected behavior without code changes.

## 4) Edge Cases & Failure Modes

| Failure mode | Spec requirement | Where handled |
|---|---|---|
| Final recognition is empty | Final results only; no unusable display updates | Existing decoder final-text gate (`src/voice/speech_decoder.py`) |
| Phrase does not map to command | Overlay still shows phrase as `unmatched` | Voice final handler classification (`src/main.py`) |
| Overlay disabled | No visual bubble; command execution preserved | Overlay gating in coordinator (`src/main.py`) |
| Rapid repeated final phrases | Single bubble reused; timer refreshed on each update | Overlay widget update/timer logic (`src/gui/widgets/voice_command_overlay.py`) |
| Duration outside `1-10s` | Must stay within accepted range | Config validation/fallback (`src/config/store.py`) |
| Overlay rendering fails | Must not block input/command handling | Fail-soft logging around overlay operations (`src/main.py`, overlay widget) |
| Overlay steals focus risk | Overlay must not capture focus | Non-activating/click-through window attributes in overlay widget |
| Multi-monitor target changes | Overlay must appear on active-window display | Display resolution on each update (`src/gui/widgets/voice_command_overlay.py`) |

## 5) Validation Checks (No Tests)

1. Enable overlay in config and start app; speak a recognized phrase; confirm one bubble appears with phrase text.
2. Speak a mapped phrase and an unmapped phrase; confirm visible state indicates `matched` and `unmatched` respectively.
3. Speak multiple phrases quickly; confirm one bubble instance updates in place and visibility timer refreshes each time.
4. Set overlay duration to `1s` and `10s`; confirm hide timing respects configured bounds.
5. Disable overlay and repeat voice commands; confirm no bubble appears while dispatch behavior remains unchanged.
6. On a dual-monitor setup, move active target window between monitors and speak phrases; confirm overlay appears on the active-window display.
7. While overlay is visible, interact with target window; confirm focus remains on the target window.
8. Review runtime logs for recognition-received and overlay-render timestamps and manually verify p95 feedback is within 300 ms under normal conditions.
