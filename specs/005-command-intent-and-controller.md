# Spec 005: Command Intent and Controller

## Goal

Implement the Command Interpretation layer: a `CommandIntent` data type that represents a parsed user command, and a `CommandController` that normalizes raw text into a `CommandIntent` or rejects it. The controller MUST be wirable into the application bootstrap with a manual debug trigger so it can be exercised before the voice pipeline exists. On successful interpretation, the resulting intent MUST be logged. Only the "fold" phrase is mapped in this spec; additional vocabulary is deferred.

## Non-Goals

- Action planning or execution (Action Planner, KeystrokeAction, WindowAction).
- Voice pipeline integration (Audio Capture, Speech Decoder).
- Full phrase vocabulary beyond "fold".
- GUI display of recognized commands or intents.
- Platform-specific behavior — the controller is platform-agnostic; platform context is an Action Planner concern.

## User Stories

- As a developer, I can feed arbitrary text into the Command Controller and receive either a structured `CommandIntent` or a rejection, so that I can verify the interpretation pipeline works before the voice subsystem exists.
- As a developer, I can trigger a command via a debug mechanism in the running application so that I can observe the intent logged at INFO level without needing a microphone.

## Functional Requirements

### CommandIntent data type (`src/commands/intent.py`)

1. The system MUST define a `CommandIntent` data type with the following fields:
   - `intent_name` — a canonical string identifier (e.g., `"fold"`).
   - `parameters` — a dictionary of key/value pairs (may be empty).
   - `target_hint` — an optional string indicating a platform, window, or table hint (may be `None`).
   - `raw_text` — the original recognized text that produced this intent.
   - `timestamp` — the time the intent was created.

2. The `CommandIntent` MUST be immutable after creation.

3. The `CommandIntent` MUST have a human-readable string representation that includes all fields.

### CommandController (`src/commands/controller.py`)

4. The system MUST define a `CommandController` class responsible for normalizing raw text into a `CommandIntent`.

5. The `CommandController` MUST expose a `process_text(text: str) -> CommandIntent | None` method.

6. `process_text` MUST normalize input text before matching:
   - Strip leading and trailing whitespace.
   - Convert to lowercase.

7. `process_text` MUST match normalized text against a phrase-to-intent vocabulary.

8. If a match is found, `process_text` MUST return a `CommandIntent` with the corresponding `intent_name`, the original text as `raw_text`, and the current time as `timestamp`.

9. If no match is found, `process_text` MUST log a DEBUG-level message indicating rejection and return `None`.

10. On successful match, `process_text` MUST log an INFO-level message containing the `intent_name` and `raw_text`.

### Vocabulary

11. The initial vocabulary MUST contain exactly one mapping: the phrase `"fold"` mapped to intent name `"fold"` with no parameters.

12. The vocabulary MUST be defined as a data structure within the `CommandController` (not loaded from an external file).

13. The vocabulary structure MUST support future extension with additional phrases, parameters, and aliases without architectural changes.

### Debug trigger

14. The system MUST provide a manual way to feed text into the `CommandController` from the running application, so that the interpretation pipeline can be exercised without a microphone or speech decoder.

15. The debug trigger MUST be accessible from the system tray context menu as a menu item.

16. When activated, the debug trigger MUST present a text input dialog to the user.

17. The text entered by the user MUST be passed to `CommandController.process_text()`.

### Application wiring (`src/main.py`)

18. The `CommandController` MUST be instantiated during application bootstrap, after `ConfigStore` and before `TrayController`.

19. If `CommandController` instantiation fails, the system MUST call `AppState.set_error("CommandController", exc)` and continue startup — it MUST NOT crash.

20. The debug trigger MUST be wired so that the tray menu item invokes the controller's `process_text` with user-supplied text.

## Non-Functional Requirements

- The `CommandController` MUST process a single text input and return within 10 milliseconds on any supported hardware.
- The `CommandIntent` data type MUST NOT depend on any GUI or platform-specific libraries.
- All logging MUST use the standard `logging` module, not `print`.
- The debug trigger dialog MUST be non-blocking to the system tray (i.e., the tray MUST remain responsive while the dialog is open).

## Acceptance Criteria

- [ ] `src/commands/intent.py` defines `CommandIntent` with all required fields; instances are immutable.
- [ ] `src/commands/controller.py` defines `CommandController` with `process_text` method.
- [ ] Passing `"fold"` (or `" Fold "`, `"FOLD"`) to `process_text` returns a `CommandIntent` with `intent_name="fold"`.
- [ ] Passing unrecognized text (e.g., `"raise"`, `"hello"`) to `process_text` returns `None`.
- [ ] Successful match is logged at INFO level; rejection is logged at DEBUG level.
- [ ] `CommandController` is instantiated in `main.py` with fault-isolated error handling.
- [ ] System tray context menu contains a debug menu item that opens a text input dialog.
- [ ] Text entered in the dialog is processed by `CommandController.process_text()`.
- [ ] The application does not crash if `CommandController` initialization fails.
- [ ] No new external dependencies are introduced.

## Notes / Open Questions

- The vocabulary contains only `"fold"` intentionally. A future spec will define the full phrase-to-intent mapping for all 8 action categories, including aliases and parameterized commands (e.g., `"raise 3x"` → `raise_bet` with `parameters={"sizing": "3x"}`).
- The debug trigger is temporary scaffolding. Once the voice pipeline (Audio Capture + Speech Decoder) is implemented, the Speech Decoder's final text output will replace the debug trigger as the input source for `CommandController`.
- The `target_hint` field on `CommandIntent` is defined but unused by the "fold" mapping. Future vocabulary entries may populate it.
