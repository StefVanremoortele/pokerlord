# Spec 004: Platform Key Binding Config

## Goal

The application MUST load a persistent, user-editable configuration file that defines
key bindings for each supported poker platform. On startup, the config is read from disk
and made available to the rest of the system. If the file does not exist, the application
MUST write a default config containing pre-populated bindings for all supported platforms
so the user has a working baseline without manual setup.

---

## Non-Goals

- No GUI for editing key bindings (JSON file only).
- No runtime hot-reload of the config file while the app is running.
- No validation or enforcement that a key binding is unique within a platform.
- No support for platforms beyond the four listed in this spec.
- No key binding _execution_ — this spec covers config shape and loading only.

---

## User Stories

- As a user, I want the app to ship with sensible default key bindings so I can start
  using it immediately without manual configuration.
- As a user, I want to edit a plain JSON file to change key bindings so I stay in
  full control without needing an in-app UI.
- As a user, I want each platform to have its own independent bindings so I can
  configure platforms differently without affecting each other.

---

## Functional Requirements

1. The system MUST support the following platforms, each identified by a canonical
   string key: `pokerstars`, `ggpoker`, `unibet`, `coinpoker`.

2. The system MUST support the following action categories for each platform:
   - `fold` — fold the current hand
   - `check_call` — check or call
   - `raise_bet` — raise or bet
   - `bet_sizing` — one or more preset raise/bet size actions (e.g. `2x`, `3x`, `pot`, `half_pot`, `all_in_sizing`)
   - `all_in` — go all-in
   - `sit_out` — toggle sit-out status
   - `return_from_sit_out` — return from sit-out
   - `auto_fold` — toggle auto-fold pre-action checkbox

3. The system MUST read the config file from `data/key_binds.json`, separate from the
   application config at `data/config.json`.

4. If the config file does not exist on startup, the system MUST create it with default
   key bindings pre-populated for all supported platforms.

5. The system MUST expose the loaded key bindings as a queryable in-memory structure,
   accessible by platform key and action name.

6. If the config file exists but contains malformed JSON, the system MUST log the error,
   transition the config subsystem to an error state, and MUST NOT overwrite the corrupt
   file.

7. If the config file exists but is missing one or more platform sections or action keys,
   the system MUST fill in the missing values from the built-in defaults without
   overwriting keys already present.

8. The system MUST persist any default-fill changes back to disk so the file stays in
   sync with the in-memory state.

9. Each key binding value MUST be expressed as a string representing a single key or
   key combination (e.g. `"f"`, `"ctrl+f"`, `"F1"`).

10. The `bet_sizing` action category MUST support a named set of sub-actions, each with
    its own key binding (e.g. `"2x": "1"`, `"pot": "4"`).

---

## Non-Functional Requirements

- Config loading MUST complete before the tray icon becomes visible.
- The config subsystem MUST NOT crash the application on any failure; all errors MUST be
  caught, logged, and result in a subsystem error state.
- The JSON file MUST be human-readable: 2-space or 4-space indentation, UTF-8 encoding,
  no trailing commas.
- Default key bindings SHOULD reflect commonly used shortcuts for each platform where
  publicly known; otherwise placeholder values MAY be used.

---

## Acceptance Criteria

- [ ] Running the app with no `data/key_binds.json` creates the file with all four platforms
      and all action keys populated with defaults.
- [ ] Deleting one platform section from `data/key_binds.json`, then restarting, causes
      that section to be re-populated from defaults and written back to disk.
- [ ] Editing a key binding in the JSON file and restarting the app causes the new value
      to be used (not overwritten by defaults).
- [ ] A config file containing invalid JSON does not crash the app; the subsystem enters
      error state and the file is left untouched.
- [ ] The in-memory config correctly returns the key binding for a given
      `(platform, action)` lookup.
- [ ] `bet_sizing` sub-actions are addressable individually by name.

---

## Notes / Open Questions

- The exact default key bindings per platform are left to the implementer's discretion;
  they SHOULD be documented in a comment block or companion doc so users can reference
  them.
- Future specs may add new platforms or action types; the merge-with-defaults behavior
  (requirement 7) is designed to handle this gracefully.
- Key bindings are stored in `data/key_binds.json`, independent of the application config
  at `data/config.json`.
