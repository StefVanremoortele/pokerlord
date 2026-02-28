# Architecture Overview

## Purpose
A desktop application that accepts voice input, converts it to text, interprets that text as commands, and either:
- routes the command to a target window as keystrokes, or
- executes the command as a window-management action.

## Primary Data Flow
1. Voice Input Recognition receives audio input and produces an audio stream/events.
2. Speech Decoding converts audio into text segments (partial + final).
3. Command Controller receives finalized text and produces a normalized Command.
4. Command-to-Action Mapping converts Command into an Action Plan:
   - KeystrokeAction (send keystrokes)
   - WindowAction (execute window operation)
5. Window Manager executes the Action Plan:
   - dispatch to a target window, or
   - perform the requested window operation.

## Architectural Style
Event-driven pipeline with clear boundaries between:
- Input capture
- Decoding
- Command interpretation
- Action planning
- Execution/routing