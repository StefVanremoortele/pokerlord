# Implementation Plan — Spec 004: Platform Key Binding Config

## 1) Summary

Build a `KeyBindStore` subsystem in `src/config/` that manages `data/key_binds.json`
independently of `data/config.json`. On startup it loads the file, deep-merges any
missing platforms or action keys from built-in defaults, writes the merged result back
to disk, and exposes an in-memory lookup by `(platform, action)`. `bet_sizing` is a
nested dict of named sub-actions. All failures are caught and surfaced as subsystem
errors via `AppState`; the app never crashes. The subsystem must be initialised in
`main.py` before the tray becomes visible.

---

## 2) Milestones

| # | Goal | Exit criteria | Depends on |
|---|------|---------------|------------|
| M1 | Default key bindings table | A single in-source dict defines all 4 platforms × all 8 action categories with string values | — |
| M2 | `KeyBindStore` — load, merge, persist | `load()` creates, merges, and writes `data/key_binds.json`; corrupt file → raises; missing keys → filled | M1 |
| M3 | In-memory query API | `get(platform, action)` and `get_sizing(platform, name)` return correct strings | M2 |
| M4 | Fault isolation & `AppState` wiring | `main.py` catches all `KeyBindStore` errors and calls `app_state.set_error()`; app still boots | M3 |

---

## 3) Task List

### M1 — Default bindings table

**M1-T1 — Define `DEFAULTS` dict in `src/config/key_binds.py`**
- Input: spec action list + 4 platform keys
- Output: module-level `DEFAULTS: dict` with all platforms and all action keys populated
- Files: `src/config/key_binds.py` (new file)
- Done: `DEFAULTS["pokerstars"]["fold"]`, `DEFAULTS["ggpoker"]["bet_sizing"]["pot"]`, etc. are all non-empty strings
- Note: `bet_sizing` value is a nested `dict[str, str]` of named sub-actions; all other actions are flat strings. Use best-known shortcuts where available; use placeholder strings (e.g. `"F1"`) otherwise.

---

### M2 — `KeyBindStore` load / merge / persist

**M2-T1 — Implement `KeyBindStore.__init__`**
- Sets `self.path = data/key_binds.json` (resolved same way `CONFIG_PATH` is in `store.py`)
- Sets `self.data: dict = {}`
- Files: `src/config/key_binds.py`
- Done: instantiating the class succeeds with no side effects

**M2-T2 — Implement `KeyBindStore.load()` — missing file path**
- If `data/key_binds.json` does not exist: write `DEFAULTS` to disk, set `self.data = deepcopy(DEFAULTS)`, log, return
- Files: `src/config/key_binds.py`
- Done: after call, file exists on disk with all 4 platforms present

**M2-T3 — Implement `KeyBindStore.load()` — corrupt file path**
- If file exists but `json.loads` raises: log the error, re-raise (caller handles `AppState` transition), do NOT write to file
- Files: `src/config/key_binds.py`
- Done: corrupt file is untouched after `load()` raises

**M2-T4 — Implement `KeyBindStore.load()` — partial file path (deep merge)**
- After successful parse: for each platform in `DEFAULTS`, for each action key in `DEFAULTS[platform]`, if absent in loaded data → insert from `DEFAULTS`
- For `bet_sizing` specifically: merge at the sub-action level (existing sub-action keys are kept; missing ones are filled)
- If any fill was applied: write merged data back to disk
- Files: `src/config/key_binds.py`
- Done: a file missing one platform section is repaired and written back; existing values are unchanged

**M2-T5 — Implement `KeyBindStore._write()`**
- Writes `self.data` to `self.path` with `indent=4`, `ensure_ascii=False`, UTF-8
- Files: `src/config/key_binds.py`
- Done: output file is human-readable; no trailing commas (standard `json.dump` guarantees this)

---

### M3 — Query API

**M3-T1 — Implement `KeyBindStore.get(platform, action) -> str`**
- Returns `self.data[platform][action]` for flat actions
- Raises `KeyError` with a descriptive message if platform or action is absent
- Files: `src/config/key_binds.py`
- Done: `store.get("pokerstars", "fold")` returns a string

**M3-T2 — Implement `KeyBindStore.get_sizing(platform, name) -> str`**
- Returns `self.data[platform]["bet_sizing"][name]`
- Raises `KeyError` with a descriptive message if any level is absent
- Files: `src/config/key_binds.py`
- Done: `store.get_sizing("ggpoker", "pot")` returns a string

---

### M4 — Fault isolation & `main.py` wiring

**M4-T1 — Wire `KeyBindStore` into `main.py`**
- Instantiate `KeyBindStore` after `ConfigStore`, before `TrayController`
- Wrap `key_bind_store.load()` in `try/except`; on exception call `app_state.set_error("KeyBindStore", exc)`
- Files: `src/main.py`
- Done: app boots whether or not `key_binds.json` exists; error state visible in tray on failure

---

## 4) Edge Cases & Failure Modes

| Failure mode | Spec req | Where handled |
|---|---|---|
| `data/key_binds.json` missing | FR4 | `load()` M2-T2 — create from defaults |
| Malformed JSON | FR6 | `load()` M2-T3 — log, raise, file untouched |
| Partial file (missing platform or action) | FR7+FR8 | `load()` M2-T4 — deep merge + write back |
| `bet_sizing` sub-actions partially missing | FR7+FR10 | M2-T4 — nested merge at sub-action level |
| `data/` directory missing | implicit | `os.makedirs(..., exist_ok=True)` in `load()` |
| `KeyBindStore` raises in `main.py` | NFR | M4-T1 — caught, `set_error`, tray stays up |

---

## 5) Validation Checks

1. **First run** — delete `data/key_binds.json`, run the app, confirm file is created with
   all 4 platforms and all action keys present.
2. **Partial file** — manually remove one platform block from `key_binds.json`, restart,
   confirm the block is restored and other values are unchanged.
3. **Edit survives restart** — change one key binding value, restart, confirm the edited
   value is still in the file and in memory (add a `logger.debug` call in `get()` to confirm).
4. **Corrupt file** — write `{bad json` to `key_binds.json`, run the app, confirm: app
   launches, tray shows error state, file is unchanged.
5. **`bet_sizing` lookup** — add a temporary `logger.debug(store.get_sizing("pokerstars", "pot"))`
   in `main.py`, run the app, confirm expected value appears in log output.
