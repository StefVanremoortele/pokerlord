# Components

## 1) Voice Pipeline

### 1.1 Audio Capture
Responsibilities:
- Acquire audio frames from microphone while "listening" is enabled.
- Emit AudioFrame events with timestamps and stream state.

Outputs:
- AudioFrame stream
- CaptureState events (started/stopped/error)

### 1.2 Speech Decoder
Responsibilities:
- Consume AudioFrame stream.
- Emit TextEvents (partial and final).

Outputs:
- TextEvent { partial_text?, final_text?, confidence?, timestamp }
- DecoderError events


## 2) Command Interpretation

### 2.1 Command Controller
Responsibilities:
- Accept final text events.
- Normalize into a CommandIntent:
  - intent_name
  - parameters
  - optional target hint (platform/window/table)
- Reject unknown/ambiguous commands deterministically.

Outputs:
- CommandIntent or Rejection


## 3) Action Planning

### 3.1 Action Planner (Command-to-Action)
Responsibilities:
- Convert CommandIntent into an ActionPlan based on:
  - active configuration profile
  - platform rules
  - user preferences (e.g., always target active table vs specific platform)
- Output actions in an ordered plan.

Outputs:
- ActionPlan (a list of Actions) or Rejection


## 4) Execution & Routing

### 4.1 Window Manager
Responsibilities:
- Maintain a stateful list of known application windows.
- Track the currently active window.
- Resolve targets (which window(s) should receive the action).
- Decide whether to:
  - dispatch keystrokes to a resolved window (cross-process), or
  - execute a local window management operation.
- Produce ExecutionResult and telemetry.

### 4.2 Keystroke Dispatcher
Responsibilities:
- Deliver keystroke sequences to a specific target window.
- Provide delivery outcome (sent/failed) and reason.

### 4.3 Window Operations
Responsibilities:
- Perform local window management commands (focus, bring-to-front, move/resize layout, sorting, etc.).
- Return operation outcome.

### 4.4 Tiling Service
Responsibilities:
- Encapsulate the logic for tiling windows.
- Read tiling configuration from the Configuration Store.
- Identify target monitors for tiling.
- Coordinate with Window Operations to execute tiling.

Outputs (for 4.x):
- ExecutionResult { success|failure|rejected, reason?, target_info?, timing? }


## 5) Configuration System

### 5.1 Configuration Store
Responsibilities:
- Persist and load user configuration.
- Maintain versioning/migrations (logical schema level).

### 5.2 Platform Profiles
Responsibilities:
- Represent per-platform command mappings and window-identification rules.
- Allow multiple profiles per platform (e.g., different hotkey layouts).

### 5.3 Configuration Builder
Responsibilities:
- GUI workflow to create/edit:
  - Platform profiles
  - Command-to-keystroke mappings
  - Window targeting rules
- Validate configs and prevent incomplete/invalid mappings.


## 6) GUI Layer

### 6.1 Task Tray Controller
Responsibilities:
- Always-available runtime controls:
  - listening on/off
  - status indicator (idle/listening/error)
  - open configuration builder
  - quick select active platform profile
  - quit

### 6.2 Main Settings / Builder Window
Responsibilities:
- Full configuration editing and diagnostics.
- Display recognized text and last executed action for transparency.