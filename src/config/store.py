"""Configuration persistence."""

import json
import logging
import os
from copy import deepcopy

logger = logging.getLogger(__name__)

DEFAULT_CONFIG: dict = {
    "tiling": {
        "mode": "grid",
        "master_ratio": 0.6,
        "master_side": "left",
        "tile_gap_px": 4,
        "preserve_aspect_ratio_grid": False,
    },
    "active_window_border": {
        "color": "#000080",  # navy blue — any CSS color string is accepted
        "thickness": 4,  # px
    },
    "voice": {
        "enabled": False,
        "model_path": "model",
        "silence_threshold_ms": 250,
        "silence_rms_threshold": 500,
        "keyword_map": {
            "fold": "fold",
        },
        "commands": {},
        "overlay": {
            "enabled": False,
            "duration_seconds": 3,
            "position": "top-center",
            "text_size": 14,
        },
    },
}

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data"
)
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")


class ConfigStore:
    def __init__(self, path: str = CONFIG_PATH):
        self.path = path
        self.data: dict = {}

    def load(self) -> dict:
        """Load config from disk, creating default if missing. Raises on corrupt file."""
        os.makedirs(os.path.dirname(self.path), exist_ok=True)

        if not os.path.exists(self.path):
            logger.info("No config file found at %s — creating default.", self.path)
            self._write(DEFAULT_CONFIG)
            self.data = dict(DEFAULT_CONFIG)
            return self.data

        with open(self.path, "r", encoding="utf-8") as f:
            raw = f.read()

        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Config file at {self.path} is corrupt: {exc}") from exc

        merged, changed = _deep_merge_defaults(deepcopy(DEFAULT_CONFIG), loaded)
        self.data = merged

        if changed:
            logger.info(
                "Config at %s was missing entries - merged defaults.", self.path
            )
            self._write(self.data)

        logger.info("Config loaded from %s.", self.path)
        return self.data

    def get(self, key: str, default: any = None) -> any:
        """Get a value from the config by key."""
        return self.data.get(key, default)

    def _write(self, data: dict) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)


def _deep_merge_defaults(defaults: dict, loaded: dict) -> tuple[dict, bool]:
    """Merge loaded data onto defaults while preserving user-defined keys."""
    changed = False
    merged: dict = {}

    for key, default_value in defaults.items():
        if key not in loaded:
            merged[key] = default_value
            changed = True
            continue

        loaded_value = loaded[key]
        if isinstance(default_value, dict) and isinstance(loaded_value, dict):
            child, child_changed = _deep_merge_defaults(default_value, loaded_value)
            merged[key] = child
            changed = changed or child_changed
        else:
            merged[key] = loaded_value

    for key, value in loaded.items():
        if key not in merged:
            merged[key] = value

    return merged, changed
