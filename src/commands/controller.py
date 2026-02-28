import re
import time
from typing import Optional
from src.commands.intent import CommandIntent, CommandRejection


class CommandController:
    COMMAND_PATTERNS = {
        r"\b(check|cek)\b": "check",
        r"\b(call|col?)\b": "call",
        r"\b(bet|betting)\b": "bet",
        r"\b(raise|rise)\b": "raise",
        r"\b(fold|fault)\b": "fold",
        r"\b(all-?in|allin|all in)\b": "allin",
        r"\b(sit out|set out)\b": "sit_out",
        r"\b(post)\b": "post",
        r"\b(flop|flop it)\b": "flop",
        r"\b(turn|turn it)\b": "turn",
        r"\b(river|river it)\b": "river",
        r"\b(check-?raise|checkraise)\b": "checkraise",
        r"\b(donate)\b": "donate",
    }

    NUMBER_PATTERN = (
        r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)\b"
    )

    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        self._compiled = {
            re.compile(p): cmd for p, cmd in self.COMMAND_PATTERNS.items()
        }

    def parse(self, text: str) -> Optional[CommandIntent]:
        text_lower = text.lower().strip()
        timestamp = time.time()

        for pattern, command in self._compiled.items():
            match = pattern.search(text_lower)
            if match:
                args = self._extract_args(text_lower, command)
                return CommandIntent(
                    name=command, args=args, raw_text=text, timestamp=timestamp
                )

        return None

    def _extract_args(self, text: str, command: str) -> dict:
        args = {}

        amount_match = re.search(r"(\d+)", text)
        if amount_match:
            args["amount"] = amount_match.group(1)

        if command in ["bet", "raise"]:
            num_match = re.search(self.NUMBER_PATTERN, text)
            if num_match:
                args["value"] = self._convert_number(num_match.group(1))

        return args

    def _convert_number(self, word: str) -> str:
        number_map = {
            "one": "1",
            "two": "2",
            "three": "3",
            "four": "4",
            "five": "5",
            "six": "6",
            "seven": "7",
            "eight": "8",
            "nine": "9",
            "ten": "10",
            "eleven": "11",
            "twelve": "12",
        }
        return number_map.get(word.lower(), word)

    def get_available_commands(self) -> list[str]:
        return list(set(self.COMMAND_PATTERNS.values()))
