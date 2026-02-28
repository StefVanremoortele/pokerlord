# Spec 003: Application Bootstrap

## Goal

Implement the minimum wiring required for Tablelord to start successfully. On launch, the application MUST load configuration, initialise a global state controller, and display a system tray icon. The app MUST remain alive if any subsystem fails to initialise, entering a visible Error state rather than crashing. No voice pipeline, command interpretation, or window management functionality is required at this stage.

## Non-Goals

- Voice capture or speech decoding.
- Command interpretation or action planning.
- Window discovery or keystroke dispatch.
- Full configuration editing UI (main settings window may be a stub).
- Platform profile loading or validation.
- Any feature beyond boot, tray visibility, and fault-safe startup.

## User Stories

- As a user, I MUST see a tray icon when I launch the application so I know it is running.
- As a user, I MUST be able to quit the application from the tray menu.
- As a developer, I MUST be able to observe the global application state (Idle / Error) reflected in the tray so I can confirm subsystem wiring is correct.

## Functional Requirements

1. The system MUST initialise a `ConfigStore` on startup; if no config file exists, it MUST create one with default values.
2. The system MUST initialise a global state controller that tracks the application state: `Idle` or `Error`.
3. The system MUST display a system tray icon immediately after startup.
4. The tray icon MUST reflect the current global state (e.g., distinct icon or tooltip for `Idle` vs `Error`).
5. The tray menu MUST include at minimum: current status label and a Quit action.
6. Selecting Quit from the tray MUST exit the application cleanly.
7. If `ConfigStore` fails to initialise, the system MUST catch the exception, log it, transition global state to `Error`, and continue running.
8. The application MUST NOT terminate due to a subsystem initialisation failure.
9. All startup exceptions MUST be logged with sufficient detail to identify the failing subsystem and error cause.

## Non-Functional Requirements

- The tray icon MUST be visible within 3 seconds of process start on a standard Windows 10/11 machine.
- The application MUST NOT require administrator privileges to start.
- No system registry modifications are permitted.
- The application MUST run without error when no platform profiles are present.

## Acceptance Criteria

- [ ] Running `python src/main.py` displays a tray icon without error.
- [ ] The tray menu contains a status label and a working Quit option.
- [ ] Quitting from the tray exits the process cleanly (exit code 0).
- [ ] Removing or corrupting the config file causes the app to start in `Error` state with a logged message — the tray icon still appears.
- [ ] Global state is `Idle` on a clean start with a valid (or newly created) config.
- [ ] No UAC prompt appears on launch when running as a standard user.

## Notes / Open Questions

- The main settings window is out of scope for this spec; its menu entry MAY be present but SHOULD be a no-op stub.
- Default config schema is not defined by this spec — `ConfigStore` only needs to load/create without crashing.
- Icon assets: use whatever is available in `src/assets/`; visual polish is not a requirement here.
