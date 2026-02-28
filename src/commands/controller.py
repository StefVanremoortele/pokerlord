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
import time

from src.commands.intent import CommandIntent

logger = logging.getLogger(__name__)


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
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_text(self, text: str) -> CommandIntent | None:
        """Normalize *text* and match against the vocabulary.

        Returns a ``CommandIntent`` on match, ``None`` on rejection.
        """
        normalized = text.strip().lower()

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
