"""Platform key binding configuration store.

Manages ``data/key_binds.json`` independently of ``data/config.json``.
On startup the file is loaded, deep-merged with built-in defaults for
any missing platforms or action keys, and the merged result is written
back to disk.  The in-memory data is then queryable by (platform, action).

Default key bindings
--------------------
pokerstars:  fold=f  check_call=c  raise_bet=r  all_in=a  sit_out=s
             return_from_sit_out=s  auto_fold=F1
             bet_sizing: 2x=1  3x=2  pot=3  half_pot=4  all_in_sizing=5

ggpoker:     fold=f  check_call=q  raise_bet=r  all_in=a  sit_out=F5
             return_from_sit_out=F5  auto_fold=F6
             bet_sizing: 2x=1  3x=2  pot=3  half_pot=4  all_in_sizing=5

unibet:      fold=f  check_call=c  raise_bet=r  all_in=a  sit_out=F7
             return_from_sit_out=F7  auto_fold=F8
             bet_sizing: 2x=1  3x=2  pot=3  half_pot=4  all_in_sizing=5

coinpoker:   fold=f  check_call=c  raise_bet=r  all_in=a  sit_out=F9
             return_from_sit_out=F9  auto_fold=F10
             bet_sizing: 2x=1  3x=2  pot=3  half_pot=4  all_in_sizing=5
"""

import json
import logging
import os
from copy import deepcopy

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# M1 — Default bindings table
# ---------------------------------------------------------------------------
# All 4 platforms × 8 action categories.
# ``bet_sizing`` is a nested dict of named sub-actions; all others are flat
# strings representing a key or key combination.

DEFAULTS: dict = {
    "global": {
        "tile_windows": "ctrl+shift+t",
        "cycle_next": "F5",
        "cycle_prev": "F6",
    },
    "pokerstars": {
        "fold": "f",
        "check_call": "c",
        "raise_bet": "r",
        "bet_sizing": {
            "2x": "1",
            "3x": "2",
            "pot": "3",
            "half_pot": "4",
            "all_in_sizing": "5",
        },
        "all_in": "a",
        "sit_out": "s",
        "return_from_sit_out": "s",
        "auto_fold": "F1",
    },
    "ggpoker": {
        "fold": "f",
        "check_call": "q",
        "raise_bet": "r",
        "bet_sizing": {
            "2x": "1",
            "3x": "2",
            "pot": "3",
            "half_pot": "4",
            "all_in_sizing": "5",
        },
        "all_in": "a",
        "sit_out": "F5",
        "return_from_sit_out": "F5",
        "auto_fold": "F6",
    },
    "unibet": {
        "fold": "f",
        "check_call": "c",
        "raise_bet": "r",
        "bet_sizing": {
            "2x": "1",
            "3x": "2",
            "pot": "3",
            "half_pot": "4",
            "all_in_sizing": "5",
        },
        "all_in": "a",
        "sit_out": "F7",
        "return_from_sit_out": "F7",
        "auto_fold": "F8",
    },
    "coinpoker": {
        "fold": "f",
        "check_call": "c",
        "raise_bet": "r",
        "bet_sizing": {
            "2x": "1",
            "3x": "2",
            "pot": "3",
            "half_pot": "4",
            "all_in_sizing": "5",
        },
        "all_in": "a",
        "sit_out": "F9",
        "return_from_sit_out": "F9",
        "auto_fold": "F10",
    },
}

# Resolve DATA_DIR the same way ConfigStore does — three levels up from this
# file to the repo root, then into ``data/``.
DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data"
)
KEY_BINDS_PATH = os.path.join(DATA_DIR, "key_binds.json")


# ---------------------------------------------------------------------------
# M2 / M3 — KeyBindStore
# ---------------------------------------------------------------------------


class KeyBindStore:
    """Load, merge, persist, and query platform key bindings."""

    def __init__(self, path: str = KEY_BINDS_PATH) -> None:
        self.path = path
        self.data: dict = {}

    def get(self, section: str, default: any = None) -> any:
        """Get a top-level section from the key bindings."""
        return self.data.get(section, default)

    # -- M2-T5 --------------------------------------------------------------
    def _write(self, data: dict) -> None:
        """Write *data* to ``self.path`` as human-readable JSON (UTF-8)."""
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    # -- M2-T2 / T3 / T4 ---------------------------------------------------
    def load(self) -> dict:
        """Load key bindings from disk, creating or merging with defaults.

        * Missing file  → create from ``DEFAULTS``, return.
        * Corrupt JSON  → log, re-raise (caller wires ``AppState``).
        * Partial file   → deep-merge missing keys from ``DEFAULTS``,
          write merged result back to disk.
        """
        os.makedirs(os.path.dirname(self.path), exist_ok=True)

        # --- missing file ---------------------------------------------------
        if not os.path.exists(self.path):
            logger.info(
                "No key-binds file found at %s — creating from defaults.",
                self.path,
            )
            self.data = deepcopy(DEFAULTS)
            self._write(self.data)
            return self.data

        # --- read existing file ---------------------------------------------
        with open(self.path, "r", encoding="utf-8") as f:
            raw = f.read()

        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.error("Key-binds file at %s is corrupt: %s", self.path, exc)
            raise

        # --- deep merge with defaults ---------------------------------------
        merged = deepcopy(DEFAULTS)
        changed = False

        for platform, default_actions in DEFAULTS.items():
            if platform not in loaded:
                # Entire platform section missing — will be filled from
                # ``merged`` (which already has the defaults).
                changed = True
                continue

            for action, default_value in default_actions.items():
                if action not in loaded[platform]:
                    # Action key missing — keep default already in ``merged``.
                    changed = True
                    continue

                if action == "bet_sizing":
                    # Merge at sub-action level.
                    user_sizing = loaded[platform]["bet_sizing"]
                    merged_sizing = dict(default_value)  # start from defaults
                    for sub_action, default_key in default_value.items():
                        if sub_action in user_sizing:
                            merged_sizing[sub_action] = user_sizing[sub_action]
                        else:
                            changed = True
                    # Preserve any user-added sub-actions not in defaults.
                    for sub_action, user_key in user_sizing.items():
                        if sub_action not in merged_sizing:
                            merged_sizing[sub_action] = user_key
                    merged[platform]["bet_sizing"] = merged_sizing
                else:
                    # Flat action — keep user value.
                    merged[platform][action] = loaded[platform][action]

            # Preserve any user-added action keys not in defaults.
            for action, value in loaded[platform].items():
                if action not in default_actions:
                    merged[platform][action] = value

        # Preserve any user-added platform sections not in defaults.
        # This now also includes the "global" section.
        for platform, actions in loaded.items():
            if platform not in DEFAULTS:
                merged[platform] = actions

        self.data = merged

        if changed:
            logger.info(
                "Key-binds file at %s was missing entries — merged defaults "
                "and written back.",
                self.path,
            )
            self._write(self.data)
        else:
            logger.info("Key bindings loaded from %s.", self.path)

        return self.data

    # -- M3-T1 --------------------------------------------------------------
    def get_action(self, platform: str, action: str) -> str:
        """Return the key binding for a flat action.

        Raises ``KeyError`` with a descriptive message if the platform or
        action is absent.
        """
        if platform not in self.data:
            raise KeyError(f"Unknown platform: {platform!r}")
        if action not in self.data[platform]:
            raise KeyError(f"Unknown action {action!r} for platform {platform!r}")
        return self.data[platform][action]

    # -- M3-T2 --------------------------------------------------------------
    def get_sizing(self, platform: str, name: str) -> str:
        """Return the key binding for a ``bet_sizing`` sub-action.

        Raises ``KeyError`` with a descriptive message if any level is
        absent.
        """
        if platform not in self.data:
            raise KeyError(f"Unknown platform: {platform!r}")
        sizing = self.data[platform].get("bet_sizing")
        if sizing is None:
            raise KeyError(f"No bet_sizing section for platform {platform!r}")
        if name not in sizing:
            raise KeyError(
                f"Unknown bet_sizing sub-action {name!r} for platform {platform!r}"
            )
        return sizing[name]
