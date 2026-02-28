from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WindowRule:
    pattern: str
    match_type: str  # "title_contains", "exact_title", "process_name"
    priority: int = 0


@dataclass
class TargetPolicy:
    preference: str  # "foreground", "most_recent", "named"


@dataclass
class CommandMapping:
    command_name: str
    keystrokes: list[str] = field(default_factory=list)
    window_operation: Optional[str] = None
    operation_params: dict = field(default_factory=dict)


@dataclass
class PlatformProfile:
    platform_id: str
    name: str
    window_rules: list[WindowRule] = field(default_factory=list)
    target_policy: TargetPolicy = field(default_factory=TargetPolicy)
    command_mappings: dict[str, CommandMapping] = field(default_factory=dict)

    def get_command_mapping(self, command_name: str) -> Optional[CommandMapping]:
        return self.command_mappings.get(command_name)


class PlatformProfiles:
    SUPPORTED = ["ggpoker", "pokerstars", "coinerpoker", "unibet"]

    @staticmethod
    def get_default_profile(platform_id: str) -> PlatformProfile:
        if platform_id == "ggpoker":
            return PlatformProfiles._ggpoker_default()
        elif platform_id == "pokerstars":
            return PlatformProfiles._pokerstars_default()
        elif platform_id == "coinerpoker":
            return PlatformProfiles._coinerpoker_default()
        elif platform_id == "unibet":
            return PlatformProfiles._unibet_default()
        else:
            return PlatformProfile(platform_id=platform_id, name=platform_id)

    @staticmethod
    def _ggpoker_default() -> PlatformProfile:
        profile = PlatformProfile(
            platform_id="ggpoker",
            name="GGPoker",
            window_rules=[
                WindowRule("GGPoker", "title_contains", priority=1),
                WindowRule("GGPoker", "process_name", priority=2),
            ],
            target_policy=TargetPolicy(preference="foreground"),
            command_mappings={
                "check": CommandMapping("check", keystrokes=["c"]),
                "call": CommandMapping("call", keystrokes=["c"]),
                "bet": CommandMapping("bet", keystrokes=["b"]),
                "raise": CommandMapping("raise", keystrokes=["r"]),
                "fold": CommandMapping("fold", keystrokes=["f"]),
                "allin": CommandMapping("allin", keystrokes=["a"]),
                "sit_out": CommandMapping("sit_out", keystrokes=["s"]),
                "post": CommandMapping("post", keystrokes=["p"]),
            },
        )
        return profile

    @staticmethod
    def _pokerstars_default() -> PlatformProfile:
        profile = PlatformProfile(
            platform_id="pokerstars",
            name="PokerStars",
            window_rules=[
                WindowRule("PokerStars", "title_contains", priority=1),
                WindowRule("PokerStars", "process_name", priority=2),
            ],
            target_policy=TargetPolicy(preference="foreground"),
            command_mappings={
                "check": CommandMapping("check", keystrokes=["c"]),
                "call": CommandMapping("call", keystrokes=["c"]),
                "bet": CommandMapping("bet", keystrokes=["b"]),
                "raise": CommandMapping("raise", keystrokes=["r"]),
                "fold": CommandMapping("fold", keystrokes=["f"]),
                "allin": CommandMapping("allin", keystrokes=["a"]),
            },
        )
        return profile

    @staticmethod
    def _coinerpoker_default() -> PlatformProfile:
        profile = PlatformProfile(
            platform_id="coinerpoker",
            name="CoinPoker",
            window_rules=[
                WindowRule("CoinPoker", "title_contains", priority=1),
            ],
            target_policy=TargetPolicy(preference="foreground"),
            command_mappings={
                "check": CommandMapping("check", keystrokes=["c"]),
                "call": CommandMapping("call", keystrokes=["c"]),
                "bet": CommandMapping("bet", keystrokes=["b"]),
                "raise": CommandMapping("raise", keystrokes=["r"]),
                "fold": CommandMapping("fold", keystrokes=["f"]),
            },
        )
        return profile

    @staticmethod
    def _unibet_default() -> PlatformProfile:
        profile = PlatformProfile(
            platform_id="unibet",
            name="Unibet Poker",
            window_rules=[
                WindowRule("Unibet", "title_contains", priority=1),
            ],
            target_policy=TargetPolicy(preference="foreground"),
            command_mappings={
                "check": CommandMapping("check", keystrokes=["c"]),
                "call": CommandMapping("call", keystrokes=["c"]),
                "bet": CommandMapping("bet", keystrokes=["b"]),
                "raise": CommandMapping("raise", keystrokes=["r"]),
                "fold": CommandMapping("fold", keystrokes=["f"]),
            },
        )
        return profile
