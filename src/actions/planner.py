from typing import Optional
from src.commands.intent import CommandIntent
from src.actions.types import ActionPlan, KeystrokeAction, WindowAction
from src.config.store import ConfigStore
from src.config.profiles import PlatformProfiles
from src.windows.manager import WindowManager


class ActionPlanner:
    def __init__(self, config_store: ConfigStore, window_manager: WindowManager):
        self.config_store = config_store
        self.window_manager = window_manager

    def create_plan(self, intent: CommandIntent) -> Optional[ActionPlan]:
        platform_id = self.config_store.active_platform
        profile = PlatformProfiles.get_default_profile(platform_id)

        mapping = profile.get_command_mapping(intent.name)
        if not mapping:
            return None

        if mapping.keystrokes:
            action = KeystrokeAction(
                keystrokes=mapping.keystrokes, target=self._resolve_target(profile)
            )
            return ActionPlan(actions=[action])

        if mapping.window_operation:
            action = WindowAction(
                operation=mapping.window_operation,
                params=mapping.operation_params,
                target=self._resolve_target(profile),
            )
            return ActionPlan(actions=[action])

        return None

    def _resolve_target(self, profile) -> Optional[str]:
        policy = profile.target_policy.preference

        if policy == "foreground":
            return "foreground"
        elif policy == "most_recent":
            return "most_recent"

        return None
