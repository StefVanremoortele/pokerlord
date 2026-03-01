"""Command normalization.

Accepts raw text (from the speech decoder or a debug trigger), normalizes
it, and attempts to match it against an internal phrase-to-intent vocabulary.
On match a ``CommandIntent`` is returned and logged at INFO level.  On
rejection ``None`` is returned and the attempt is logged at DEBUG level.

Vocabulary
----------
The vocabulary is an in-memory dict keyed by normalized phrase.  Each value
is a dict with ``intent_name`` (str) and ``parameters`` (dict).  The
structure supports future extension with additional phrases, parameters,
and aliases without changing the lookup logic — just add entries.

Initial vocabulary (spec 005):
    "fold" -> intent_name="fold", parameters={}
"""

import logging
import re
import time

from dataclasses import dataclass

from src.commands.intent import CommandIntent

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ActionPanelCommand:
    """Metadata for a command exposed in the tray Action Panel."""

    command_id: str
    label: str
    intent_name: str
    requires_confirmation: bool = False
    group: str | None = None


class CommandController:
    """Normalize raw text into a :class:`CommandIntent` or reject it."""

    def __init__(self) -> None:
        # ----------------------------------------------------------------
        # Vocabulary — keyed by *normalized* phrase (lowercase, stripped).
        # Each value carries the intent name and default parameters that
        # will be copied into the resulting CommandIntent.
        #
        # To add a new command or alias, insert another entry.  To add
        # parameterized commands (e.g. "raise 3x"), a future spec may
        # extend the lookup with pattern-based matching; the current
        # exact-match path will remain the fast default.
        # ----------------------------------------------------------------
        self._vocabulary: dict[str, dict] = {
            "fold": {
                "intent_name": "fold",
                "parameters": {},
            },
            "call": {
                "intent_name": "check_call",
                "parameters": {},
            },
            "check": {
                "intent_name": "check_call",
                "parameters": {},
            },
            "raise": {
                "intent_name": "raise_bet",
                "parameters": {},
            },
            "all in": {
                "intent_name": "all_in",
                "parameters": {},
            },
        }

        self._action_panel_catalog: dict[str, ActionPanelCommand] = {
            "tile_windows": ActionPanelCommand(
                command_id="tile_windows",
                label="Tile Windows",
                intent_name="tile_windows",
                requires_confirmation=False,
                group="Window Management",
            ),
            "cycle_next": ActionPanelCommand(
                command_id="cycle_next",
                label="Cycle Next Window",
                intent_name="cycle_next",
                requires_confirmation=False,
                group="Window Management",
            ),
            "cycle_prev": ActionPanelCommand(
                command_id="cycle_prev",
                label="Cycle Previous Window",
                intent_name="cycle_prev",
                requires_confirmation=False,
                group="Window Management",
            ),
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_text(self, text: str) -> CommandIntent | None:
        """Normalize *text* and match against the vocabulary.

        Returns a ``CommandIntent`` on match, ``None`` on rejection.
        """
        normalized = self.normalize_text(text)

        entry = self._vocabulary.get(normalized)

        if entry is None:
            logger.debug("Command rejected — no vocabulary match for %r", text)
            return None

        intent = CommandIntent(
            intent_name=entry["intent_name"],
            parameters=dict(entry["parameters"]),
            target_hint=None,
            raw_text=text,
            timestamp=time.time(),
        )

        logger.info(
            "CommandIntent matched: intent_name=%s raw_text=%r",
            intent.intent_name,
            intent.raw_text,
        )

        return intent

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize command text for deterministic exact matching."""
        lowered = text.strip().lower()
        no_punctuation = re.sub(r"[^\w\s]", "", lowered)
        collapsed = re.sub(r"\s+", " ", no_punctuation)
        return collapsed.strip()

    def get_action_panel_catalog(self) -> list[ActionPanelCommand]:
        """Return Action Panel command metadata in stable insertion order."""
        return list(self._action_panel_catalog.values())

    def get_action_panel_command(self, command_id: str) -> ActionPanelCommand | None:
        """Return Action Panel command metadata by ID."""
        return self._action_panel_catalog.get(command_id)

    def intent_from_action_command(self, command_id: str) -> CommandIntent | None:
        """Build a CommandIntent from an Action Panel command ID."""
        command = self.get_action_panel_command(command_id)
        if command is None:
            return None

        return CommandIntent(
            intent_name=command.intent_name,
            parameters={},
            target_hint=None,
            raw_text=f"action_panel:{command.command_id}",
            timestamp=time.time(),
        )

    def intent_from_command_id(
        self, command_id: str, raw_text: str | None = None
    ) -> CommandIntent | None:
        """Build a CommandIntent from a generic command identifier."""
        action_intent = self.intent_from_action_command(command_id)
        if action_intent is not None:
            return action_intent

        normalized = self.normalize_text(command_id)
        entry = self._vocabulary.get(normalized)
        if entry is None:
            return None

        return CommandIntent(
            intent_name=entry["intent_name"],
            parameters=dict(entry["parameters"]),
            target_hint=None,
            raw_text=raw_text or f"command_id:{command_id}",
            timestamp=time.time(),
        )
