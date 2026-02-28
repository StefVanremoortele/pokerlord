# Sequences

## A) Voice-driven Keystroke Dispatch
1. Audio Capture emits AudioFrames while listening is enabled.
2. Speech Decoder emits FinalText.
3. Command Controller converts FinalText -> CommandIntent (or Reject).
4. Action Planner uses active PlatformProfile(s) -> ActionPlan with KeystrokeAction.
5. Window Manager resolves TargetSelector -> TargetWindow.
6. Keystroke Dispatcher sends sequence to TargetWindow.
7. ExecutionResult returned to GUI (status + audit log).

## B) Voice-driven Window Operation
1-4 same as above, but ActionPlan contains WindowAction.
5. Window Manager executes the WindowAction locally.
6. ExecutionResult returned to GUI

## C) Task Tray Control
- User toggles listening:
  TaskTrayController -> Application State -> Audio Capture start/stop
- User switches active profile:
  TaskTrayController -> Configuration Store -> Active profile updated -> planner uses new mapping