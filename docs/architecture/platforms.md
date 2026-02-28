# Platform Profiles & Targeting

## Supported Platforms
- ggpoker
- pokerstars
- coinerpoker
- unibet

## What a Platform Profile Defines
1) Window identification
- A rule set that classifies windows as belonging to the platform.
- Rules must be ordered and deterministic.
- Must support multiple simultaneous windows (multiple tables).

2) Target selection policy
- How to choose a target among multiple candidate windows:
  - prefer foreground table
  - prefer most-recently-active within platform
  - prefer a named/numbered table (if configured)

3) Command mappings
- Map a normalized CommandIntent to:
  - keystrokes intended for that platform’s client
  - or a window operation (e.g., switch table, focus next)

4) Overrides & variants
- Allow per-user overrides without editing the base platform profile (layered config concept).