# Domain Model (Conceptual)

## Core Types

### AudioStream
A stream of audio frames/events with timestamps and lifecycle markers (start/stop/error).

### TextEvent
- partial_text: optional
- final_text: optional
- confidence: optional
- timestamp

### Command
- name: canonical command identifier
- args: key/value parameters
- target: optional TargetSelector
- raw_text: original recognized text
- timestamp

### TargetSelector
Describes how a target window is chosen.
Examples: active window, window by title match, window by application identifier.

### ActionPlan
An ordered plan of actions to execute.
- actions: [Action]

### Action (sum type)
- KeystrokeAction
  - keystrokes: ordered sequence
  - target: optional TargetSelector
- WindowAction
  - operation: identifier
  - params: key/value
  - target: optional TargetSelector
- CompositeAction
  - actions: [Action]

### ExecutionResult
- status: success | failure | rejected
- reason: optional
- telemetry: optional metadata

### Window
Represents a managed window and its state.
- hwnd: integer
- title: string
- is_active: boolean
- last_focused: timestamp

### MonitorInfo
Information about a connected monitor.
- index: integer
- handle: integer (OS-specific)
- device_name: string
- full_rect: tuple (left, top, right, bottom)
- work_rect: tuple (left, top, right, bottom)
