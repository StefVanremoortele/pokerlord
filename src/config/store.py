"""Configuration persistence."""

import json
import logging
import os

logger = logging.getLogger(__name__)

DEFAULT_CONFIG: dict = {
    "active_window_border": {
        "color": "#000080",  # navy blue — any CSS color string is accepted
        "thickness": 4,  # px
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
            self.data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Config file at {self.path} is corrupt: {exc}") from exc

        logger.info("Config loaded from %s.", self.path)
        return self.data

    def get(self, key: str, default: any = None) -> any:
        """Get a value from the config by key."""
        return self.data.get(key, default)

    def _write(self, data: dict) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
