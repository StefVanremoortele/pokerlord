# Feature 001: Project Structure Specification

## 1. Project Overview

**Project Name**: Tablelord  
**Purpose**: Windows-only Python application that manages desktop windows using Vosk voice control  
**Target OS**: Windows 10/11  
**Language**: Python 3.11+  

## 2. Technology Stack

| Component | Technology |
|-----------|------------|
| GUI Framework | PyQt |
| Voice Recognition | Vosk (offline) |
| Window Management | win32 APIs |
| Cross-process Input | pywinauto / win32 |
| System Tray | PyQt QSystemTrayIcon |

## 3. Core Functionality

- Capture microphone audio and transcribe to text (offline Vosk)
- Interpret text into structured commands
- Resolve target window(s) based on platform configuration
- Execute keystroke dispatch or window management operations
- Provide GUI + system tray for runtime control and configuration

## 4. Supported Platforms

- ggpoker
- pokerstars
- coinerpoker
- unibet

## 5. Component Architecture

### 5.1 Voice Pipeline
- **Audio Capture**: Acquires audio frames from microphone, emits AudioFrame events
- **Speech Decoder**: Consumes AudioFrame, emits TextEvent (partial/final)

### 5.2 Command Interpretation
- **Command Controller**: Normalizes final text into CommandIntent with intent_name, parameters, target hint

### 5.3 Action Planning
- **Action Planner**: Converts CommandIntent into ActionPlan (KeystrokeAction or WindowAction)

### 5.4 Execution & Routing
- **Window Manager**: Resolves targets, decides between keystroke dispatch or window operation
- **Keystroke Dispatcher**: Delivers keystroke sequences to target window
- **Window Operations**: Performs local window management (focus, bring-to-front, move/resize)

### 5.5 Configuration System
- **Configuration Store**: Persists/loads user configuration with versioning
- **Platform Profiles**: Per-platform command mappings and window identification rules
- **Configuration Builder**: GUI workflow to create/edit profiles and mappings

### 5.6 GUI Layer
- **Task Tray Controller**: Always-available controls (listening on/off, status, quick platform select, quit)
- **Main Settings Window**: Full configuration editing and diagnostics

## 6. Data Flow

```
Voice Input → Audio Capture → Speech Decoder → TextEvent
    → Command Controller → CommandIntent
    → Action Planner → ActionPlan
    → Window Manager → ExecutionResult
    → (Keystroke Dispatch OR Window Operations) → Target Window
```

## 7. State Model

### Global States
- Idle: not listening
- Listening: capturing audio + decoding
- Error: subsystem failed but app remains controllable

### Subsystem States
- AudioCapture: stopped | running | error
- CommandExecution: disabled | enabled | error
- Decoder: ready | processing | error
- Config: loaded | invalid | migrating
- WindowDiscovery: ready | scanning | error

## 8. Domain Model

### Core Types
- **AudioStream**: Stream of audio frames with timestamps and lifecycle markers
- **TextEvent**: partial_text?, final_text?, confidence?, timestamp
- **Command**: name, args, target?, raw_text, timestamp
- **TargetSelector**: active window, title match, or application identifier
- **ActionPlan**: Ordered list of Actions
- **Action**: KeystrokeAction | WindowAction | CompositeAction
- **ExecutionResult**: success | failure | rejected, reason?, telemetry?

## 9. Project Structure

```
pokerlord/
├── src/
│   ├── voice/
│   │   ├── __init__.py
│   │   ├── audio_capture.py      # Microphone audio acquisition
│   │   └── speech_decoder.py     # Vosk speech-to-text
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── controller.py         # Command normalization
│   │   └── intent.py             # CommandIntent definition
│   ├── actions/
│   │   ├── __init__.py
│   │   ├── planner.py            # Command-to-Action conversion
│   │   ├── keystroke.py          # KeystrokeAction
│   │   └── window_ops.py         # WindowAction
│   ├── windows/
│   │   ├── __init__.py
│   │   ├── manager.py            # Window discovery and resolution
│   │   ├── dispatcher.py         # Cross-process keystroke dispatch
│   │   └── operations.py        # Local window operations
│   ├── config/
│   │   ├── __init__.py
│   │   ├── store.py              # Configuration persistence
│   │   ├── profiles.py           # Platform profile definitions
│   │   └── builder.py            # Configuration UI builder
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── main_window.py        # Main settings window
│   │   ├── tray.py               # System tray controller
│   │   └── widgets/              # Reusable UI components
│   └── main.py                   # Application entry point
├── docs/
│   └── architecture/             # Architecture documents (source of truth)
├── specs/                        # Feature specifications
├── data/                         # Runtime data (configs, logs)
└── models/                       # Vosk model files
```

## 10. Platform Profile Structure

Each platform profile defines:
1. Window identification rules (ordered, deterministic)
2. Target selection policy (foreground, most-recently-active, named table)
3. Command-to-keystroke mappings
4. Per-user overrides support

## 11. Constraints

- Windows 10/11 only
- Python 3.11+
- Offline Vosk models only (no cloud APIs)
- No administrator privileges required
- No system registry modifications
- Fail safely with graceful error handling
- No test writing (per CONSTITUTION.md)
