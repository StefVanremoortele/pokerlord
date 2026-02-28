# Application State Model

## Global States
- Idle: not listening
- Listening: capturing audio + decoding
- Error: a subsystem failed (capture/decoder/config); app remains controllable

## Subsystem States
- AudioCapture: stopped | running | error
- CommandExecution: disabled | enabled | error
- Decoder: ready | processing | error
- Config: loaded | invalid | migrating
- WindowDiscovery: ready | scanning | error

## State Transitions (high level)
- Idle -> Listening: user enables listening (task tray or main UI)
- Listening -> Idle: user disables listening
- Any -> Error: subsystem raises fatal error event
- Error -> Idle/Listening: user acknowledges + subsystem recovers