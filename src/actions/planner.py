"""Command-to-Action conversion."""

import logging
from typing import Optional

from src.actions.keystroke import KeystrokeAction
from src.commands.intent import CommandIntent
from src.config.key_binds import KeyBindStore
from src.windows.manager import WindowManager

logger = logging.getLogger(__name__)


class CommandPlanner:
    """Convert command intents into executable keystroke actions."""

    def __init__(self, key_bind_store: KeyBindStore) -> None:
        self.key_bind_store = key_bind_store

    def plan(
        self, intent: CommandIntent, manager: WindowManager
    ) -> Optional[KeystrokeAction]:
        """
        Convert a CommandIntent into a KeystrokeAction.

        Args:
            intent: The parsed command intent to convert
            manager: The window manager for resolving target context

        Returns:
            A KeystrokeAction if the command is known, None otherwise
        """
        if not intent.intent_name:
            logger.debug("No intent name - cannot plan action")
            return None

        try:
            # Try global commands first (no platform context)
            if intent.intent_name in {"tile_windows", "cycle_next", "cycle_prev"}:
                return self._plan_global_command(intent)

            # Get active platform for context-specific commands
            active_window = manager.get_active_window()
            if not active_window:
                logger.debug("No active window - cannot plan platform command")
                return None

            platform = active_window.platform
            return self._plan_platform_command(intent, platform)

        except Exception as exc:
            logger.error("Error planning action for %r: %s", intent.intent_name, exc)
            return None

    def _plan_global_command(self, intent: CommandIntent) -> KeystrokeAction:
        """Plan a global command that doesn't require platform context."""
        keystrokes = self._lookup_global_key(intent.intent_name)
        if not keystrokes:
            logger.debug("No key binding for global command %r", intent.intent_name)
            return None

        return KeystrokeAction(keystrokes=[keystrokes])

    def _plan_platform_command(
        self, intent: CommandIntent, platform: str
    ) -> KeystrokeAction:
        """Plan a platform-specific command."""
        keystrokes = self._lookup_platform_key(platform, intent.intent_name)
        if not keystrokes:
            logger.debug(
                "No key binding for %r on platform %r", intent.intent_name, platform
            )
            return None

        return KeystrokeAction(keystrokes=[keystrokes])

    def _lookup_global_key(self, action: str) -> str | None:
        """Look up a key binding from the global section."""
        try:
            return self.key_bind_store.get_action("global", action)
        except KeyError:
            return None

    def _lookup_platform_key(self, platform: str, action: str) -> str | None:
        """Look up a key binding from a specific platform."""
        try:
            return self.key_bind_store.get_action(platform, action)
        except KeyError:
            return None


# Convenience function for direct use


def plan_command(
    intent: CommandIntent, manager: WindowManager, key_bind_store: KeyBindStore
) -> Optional[KeystrokeAction]:
    """Plan a command intent to a keystroke action.

    Args:
        intent: The command intent to convert
        manager: The window manager for context
        key_bind_store: The key binding store for lookups

    Returns:
        A KeystrokeAction if the command is known, None otherwise
    """
    planner = CommandPlanner(key_bind_store)
    return planner.plan(intent, manager)
