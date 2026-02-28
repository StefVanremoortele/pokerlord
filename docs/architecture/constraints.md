# Constraints

## Runtime / Platform
- OS: Windows only
- Python: 3.11
- GUI: PyQt-based desktop UI with a task tray presence

## Core Libraries (expected)
- Voice: vosk
- Audio/Signal: sounddevice, numpy, scipy
- Windows integration: win32.types

## Product Requirements
- Recognize voice -> decode text -> command controller -> map to keystrokes -> window manager routes:
  - dispatch keystrokes to a target window (often other processes)
  - or execute a local window-management command
- Must support platform-specific keystroke mappings via configuration profiles for concurrently running:
  - ggpoker, pokerstars, coinerpoker, unibet
- Must include a configuration builder UI to create/edit mappings per platform.
- Must operate from task tray (start/stop voice, status, quick actions, open config).