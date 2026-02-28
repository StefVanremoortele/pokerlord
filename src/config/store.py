import json
import os
from pathlib import Path
from typing import Any, Optional

CONFIG_VERSION = 1


class ConfigStore:
    def __init__(self, config_path: Optional[str] = None):
        if config_path:
            self.config_path = Path(config_path)
        else:
            base_dir = Path(__file__).parent.parent.parent
            self.config_path = base_dir / "data" / "config.json"

        self.config: dict = {}
        self._ensure_data_dir()

    def _ensure_data_dir(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> bool:
        if not self.config_path.exists():
            return self._create_default()

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)

            if self.config.get("version", 0) < CONFIG_VERSION:
                self._migrate()

            return True
        except (json.JSONDecodeError, IOError):
            return False

    def save(self) -> bool:
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
            return True
        except IOError:
            return False

    def _create_default(self) -> bool:
        self.config = {
            "version": CONFIG_VERSION,
            "active_platform": "ggpoker",
            "listening_enabled": False,
            "vosk_model_path": "",
            "profiles": {},
            "window_rules": {},
            "command_mappings": {},
        }
        return self.save()

    def _migrate(self):
        current = self.config.get("version", 0)
        if current < CONFIG_VERSION:
            self.config["version"] = CONFIG_VERSION
            self.save()

    def get(self, key: str, default: Any = None) -> Any:
        return self.config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.config[key] = value

    @property
    def active_platform(self) -> str:
        return self.config.get("active_platform", "ggpoker")

    @active_platform.setter
    def active_platform(self, value: str):
        self.config["active_platform"] = value
