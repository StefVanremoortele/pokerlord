# Spec 002: Project Structure Scaffold

## Goal

Establish the canonical directory tree and stub module files for Tablelord as defined in spec 001. The scaffold creates all packages, subpackages, and placeholder source files so that every module can be imported successfully and contributors have a clear, consistent home for each subsystem before any logic is written.

## Non-Goals

- No implementation logic of any kind (no classes, functions, or variables beyond module docstrings).
- No dependency installation or `requirements.txt` changes.
- No modification of existing files (`src/__init__.py`, `src/main.py`, `src/assets/`).
- No configuration, data, or model files beyond `.gitkeep` trackers.

## User Stories

- As a developer, I MUST be able to import any module in `src/` without an `ImportError` so I can begin implementing a subsystem without first resolving missing package scaffolding.
- As a developer, I MUST know exactly which file to open for a given subsystem based on the directory structure alone.

## Functional Requirements

1. The system MUST contain the following packages, each with an `__init__.py`:
   - `src/voice/`
   - `src/commands/`
   - `src/actions/`
   - `src/windows/`
   - `src/config/`
   - `src/gui/`
   - `src/gui/widgets/`

2. The system MUST contain the following stub modules, each containing only a module-level docstring:

   | File | Docstring |
   |------|-----------|
   | `src/voice/audio_capture.py` | Microphone audio acquisition. |
   | `src/voice/speech_decoder.py` | Vosk speech-to-text. |
   | `src/commands/controller.py` | Command normalization. |
   | `src/commands/intent.py` | CommandIntent definition. |
   | `src/actions/planner.py` | Command-to-Action conversion. |
   | `src/actions/keystroke.py` | KeystrokeAction. |
   | `src/actions/window_ops.py` | WindowAction. |
   | `src/windows/manager.py` | Window discovery and resolution. |
   | `src/windows/dispatcher.py` | Cross-process keystroke dispatch. |
   | `src/windows/operations.py` | Local window operations. |
   | `src/config/store.py` | Configuration persistence. |
   | `src/config/profiles.py` | Platform profile definitions. |
   | `src/config/builder.py` | Configuration UI builder. |
   | `src/gui/main_window.py` | Main settings window. |
   | `src/gui/tray.py` | System tray controller. |

3. The root MUST contain `data/` and `models/` directories, each tracked via a `.gitkeep` file.

4. Existing files (`src/__init__.py`, `src/main.py`, `src/assets/`) MUST NOT be modified or deleted.

## Non-Functional Requirements

- All created `__init__.py` files MUST be empty (no imports, no side effects).
- Stub modules MUST contain only a module docstring — no imports, no classes, no functions.
- The structure MUST match spec 001 §9 exactly; no additional files or directories are permitted.

## Acceptance Criteria

- [ ] All 7 `__init__.py` package files exist.
- [ ] All 15 stub module files exist, each containing only its docstring.
- [ ] `data/.gitkeep` and `models/.gitkeep` exist.
- [ ] Running the following command from the repo root produces no output and exits with code 0:
  ```
  python -c "import src.voice, src.voice.audio_capture, src.voice.speech_decoder, src.commands, src.commands.controller, src.commands.intent, src.actions, src.actions.planner, src.actions.keystroke, src.actions.window_ops, src.windows, src.windows.manager, src.windows.dispatcher, src.windows.operations, src.config, src.config.store, src.config.profiles, src.config.builder, src.gui, src.gui.main_window, src.gui.tray, src.gui.widgets"
  ```
- [ ] `src/main.py`, `src/__init__.py`, and `src/assets/` are unchanged.

## Notes / Open Questions

- None. Spec 001 §9 is the authoritative source for the directory layout; this spec only operationalises it.
