# System Context

## External Actors
- User: interacts via voice and via GUI/task tray.
- Online poker client windows (external processes): receive keystrokes, mouse click events, and focus changes.
- OS windowing system: provides window enumeration/activation and input dispatch primitives.

## System Responsibilities
- Capture microphone audio and transcribe to text.
- Interpret text into structured commands.
- Resolve target window(s) based on platform configuration and window discovery.
- Execute either:
  - keystroke dispatch to external process windows, or
  - internal window-management operations.
- Provide a GUI + task tray to control runtime state and edit configuration.