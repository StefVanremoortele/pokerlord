# Implementation Plan — Spec 005: Command Intent and Controller

## 1) Summary

Build the Command Interpretation layer across two modules: an immutable
`CommandIntent` data type in `src/commands/intent.py` and a `CommandController`
in `src/commands/controller.py` that normalizes raw text into a `CommandIntent`
or rejects it. The initial vocabulary contains a single phrase (`"fold"`).
A debug trigger is added to the system tray context menu so a developer can
type text into an input dialog and have it processed by the controller without
a microphone. The controller is wired into `main.py` with fault-isolated error
handling. Successful intents are logged at INFO; rejections at DEBUG.

---

## 2) Milestones

| # | Goal | Exit criteria | Depends on |
|---|------|---------------|------------|
| M1 | `CommandIntent` data type | `src/commands/intent.py` exports an immutable `CommandIntent` with all 5 required fields and a human-readable `__repr__` | — |
| M2 | `CommandController` with vocabulary and `process_text` | `CommandController.process_text("fold")` returns a `CommandIntent`; unrecognized text returns `None`; correct log levels emitted | M1 |
| M3 | Debug trigger in system tray | Tray context menu has a "Debug Command…" item that opens a text input dialog and feeds the entered text to `CommandController.process_text()` | M2 |
| M4 | Application wiring and fault isolation | `CommandController` instantiated in `main.py` between `ConfigStore` and `TrayController`; failure calls `app_state.set_error()`; debug trigger connected | M2, M3 |

---

## 3) Task List

### M1 — `CommandIntent` data type

**M1-T1 — Define `CommandIntent` in `src/commands/intent.py`**
- Input: spec requirement 1–3 (5 fields, immutable, readable repr)
- Output: a frozen dataclass (or equivalent) with fields `intent_name: str`, `parameters: dict`, `target_hint: str | None`, `raw_text: str`, `timestamp: float`
- Files: `src/commands/intent.py`
- Done: `CommandIntent(intent_name="fold", parameters={}, target_hint=None, raw_text="fold", timestamp=time.time())` succeeds; attempting to assign an attribute raises an error; `repr()` includes all fields
- Notes: MUST NOT import any GUI or platform-specific modules. `parameters` should be stored as an immutable mapping to preserve full immutability (a plain dict would allow mutation of the field contents). However, frozen dataclass with a dict field is acceptable if the spec's immutability requirement is interpreted as "no reassignment of fields" — clarify at implementation time.

---

### M2 — `CommandController` with vocabulary

**M2-T1 — Define `CommandController` class in `src/commands/controller.py`**
- Input: spec requirements 4, 12, 13
- Output: class with an `__init__` that sets up the vocabulary data structure
- Files: `src/commands/controller.py`
- Done: `CommandController()` instantiates without error

**M2-T2 — Define the vocabulary data structure**
- Input: spec requirements 11, 12, 13
- Output: internal vocabulary mapping (e.g., `dict[str, dict]`) keyed by normalized phrase, containing intent name and default parameters
- Files: `src/commands/controller.py`
- Done: the vocabulary contains the single entry `"fold" -> {"intent_name": "fold", "parameters": {}}`; the structure supports adding new entries with parameters and aliases without changing the lookup logic

**M2-T3 — Implement `process_text(text: str) -> CommandIntent | None`**
- Input: spec requirements 5–10
- Output: method that normalizes input (strip + lowercase), looks up in vocabulary, returns `CommandIntent` on match or `None` on miss
- Files: `src/commands/controller.py`
- Done: `process_text("fold")` returns a `CommandIntent` with `intent_name="fold"`; `process_text(" FOLD ")` also matches; `process_text("raise")` returns `None`; INFO log on match, DEBUG log on rejection

---

### M3 — Debug trigger in system tray

**M3-T1 — Add "Debug Command…" menu item to `TrayController`**
- Input: spec requirements 14–16
- Output: new menu item in `_build_menu()` placed between the status label separator and the Quit item; item triggers a callback
- Files: `src/gui/tray.py`
- Done: tray context menu shows "Debug Command…" item; clicking it fires the connected callback
- Notes: the `TrayController` constructor must accept an optional `debug_command_callback` parameter so `main.py` can wire the behavior

**M3-T2 — Implement text input dialog**
- Input: spec requirements 16, non-functional requirement (non-blocking dialog)
- Output: when the "Debug Command…" menu item is clicked, a `QInputDialog.getText()` dialog appears; if the user confirms, the entered text is passed to the callback
- Files: `src/gui/tray.py`
- Done: clicking the menu item opens an input dialog; entering text and pressing OK invokes the callback with the text; pressing Cancel does nothing; the tray remains responsive while the dialog is shown

---

### M4 — Application wiring and fault isolation

**M4-T1 — Instantiate `CommandController` in `main.py`**
- Input: spec requirements 18, 19
- Output: `CommandController` created after `ConfigStore` load block and before `TrayController`; wrapped in `try/except` calling `app_state.set_error("CommandController", exc)` on failure
- Files: `src/main.py`
- Done: app boots successfully; if `CommandController()` raises, error state is set and app continues

**M4-T2 — Wire debug trigger callback**
- Input: spec requirement 20
- Output: a callback function defined in `main.py` that calls `command_controller.process_text(text)` is passed to `TrayController` as `debug_command_callback`
- Files: `src/main.py`
- Done: clicking "Debug Command…" in tray, typing "fold", pressing OK → INFO log with `intent_name=fold` appears; typing "hello" → DEBUG rejection log appears
- Notes: if `CommandController` failed to initialize, the debug menu item should either be absent or gracefully handle the missing controller (log a warning, do nothing)

---

## 4) Edge Cases & Failure Modes

| Failure mode | Spec req | Where handled |
|---|---|---|
| Empty string passed to `process_text` | FR6 | `process_text` — normalizes to `""`, no vocabulary match, returns `None` with DEBUG log |
| Whitespace-only string passed to `process_text` | FR6 | Same as empty string after strip |
| `CommandController` constructor raises | FR19 | `main.py` M4-T1 — caught, `set_error("CommandController", exc)`, app continues |
| User cancels input dialog | FR16 | M3-T2 — callback is not invoked; no side effects |
| `CommandController` is `None` when debug trigger fires (init failed) | FR19+FR20 | M4-T2 — callback checks if controller exists before calling `process_text`; logs warning if missing |
| Very long input string | implicit | `process_text` — no vocabulary match after normalization, returns `None` |

---

## 5) Validation Checks

1. **Match "fold"** — run the app, click "Debug Command…" in tray, type `fold`,
   press OK. Confirm INFO log line: `CommandIntent matched: intent_name=fold raw_text=fold`.

2. **Case/whitespace normalization** — repeat with input `" FOLD "`. Confirm same
   INFO log with `raw_text= FOLD ` (original preserved) and `intent_name=fold`.

3. **Rejection** — type `hello` in the debug dialog. Confirm DEBUG log line indicating
   rejection and no `CommandIntent` logged at INFO.

4. **Cancel dialog** — click "Debug Command…", then press Cancel. Confirm no log
   output related to command processing.

5. **Controller init failure** — temporarily break the `CommandController.__init__`
   (e.g., raise `RuntimeError`), run the app. Confirm: app boots, tray shows error
   state, "Debug Command…" does not crash the app if clicked.

6. **Immutability** — in a Python REPL, create a `CommandIntent` instance, attempt
   to reassign `intent.intent_name = "x"`. Confirm it raises an error.
