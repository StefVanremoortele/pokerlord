# Tablelord
# Project: Windows Python Window Manager with Vosk Voice Control

## 1. Scope
You are building a Windows-only Python application that:
- Manages desktop windows (enumerate, focus, move, resize, maximize, restore).
- Accepts offline voice commands using Vosk.

Do not expand scope beyond this.

## 2. Platform Constraints
- Target OS: Windows 10/11 only.
- Language: Python 3.11+.
- Use reliable, maintained libraries only.
- Prefer minimal dependencies.

## 3. Testing Prohibition (Hard Rule)
- Do NOT write unit tests.
- Do NOT write integration tests.
- Do NOT suggest writing tests.
- Do NOT execute or simulate tests.
- Do NOT add test frameworks or CI configuration.

## 4. Execution Principles
- Produce runnable code only.
- Avoid placeholders, stubs, or unfinished scaffolding.
- Do not generate example test cases.
- Do not add mock environments.

## 5. Safety & Boundaries
- Do not modify system registry.
- Do not require administrator privileges.
- Do not disable security features.
- Fail safely and handle errors gracefully.

## 6. Voice Processing Rules
- Use offline Vosk models only.
- No cloud speech APIs.
- Handle missing microphone or model without crashing.

## 7. Code Discipline
- Keep code clear and explicit.
- Avoid speculative features.
- Do not refactor unless necessary for correctness.
- Do not introduce abstractions that are not immediately required.

## 8. Communication Rules
- Do not recommend adding tests.
- Do not recommend architectural overhauls unless explicitly asked.
- Stay within requested scope.

## 9. Authoritative Architecture Sources
Before modifying behavior, the agent MUST consult:
- docs/architecture/overview.md (system flow and boundaries)
- docs/architecture/components.md (component responsibilities)
- docs/architecture/domain-model.md (core data structures)
- docs/architecture/platforms.md (platform profile rules)
- docs/architecture/config-builder.md (configuration rules)
- docs/architecture/state-model.md (valid state transitions)

## 10. Modification Rules
- Do not alter architectural boundaries without explicit instruction.
- If a requested change conflicts with docs/architecture/*, update architecture first.
- Never silently change domain model semantics.
- Platform profile logic must remain configuration-driven.

## 11. Project Scope
This application:
- Captures voice
- Converts to text
- Maps text to commands
- Converts commands to keystrokes or window actions
- Dispatches actions to online poker client windows
- Provides GUI + task tray + configuration builder
Nothing outside this scope is core.

## 12. Technologies
- Windows-only
- Python 3.11
- PyQt GUI with task tray
- Cross-process keystroke dispatch
- Platform-specific configuration (ggpoker, pokerstars, coinerpoker, unibet)
- No test writing

## Warning
These documents are the source of truth for system structure.
Do not contradict them.
