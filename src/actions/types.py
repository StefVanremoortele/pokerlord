from dataclasses import dataclass
from typing import Optional


@dataclass
class KeystrokeAction:
    keystrokes: list[str]
    target: Optional[str] = None

    def __repr__(self):
        return f"KeystrokeAction(keystrokes={self.keystrokes}, target={self.target})"


@dataclass
class WindowAction:
    operation: str
    params: dict
    target: Optional[str] = None

    def __repr__(self):
        return f"WindowAction(operation={self.operation}, params={self.params})"


@dataclass
class CompositeAction:
    actions: list

    def __repr__(self):
        return f"CompositeAction(actions={self.actions})"


@dataclass
class ActionPlan:
    actions: list

    def __repr__(self):
        return f"ActionPlan(actions={self.actions})"


@dataclass
class ExecutionResult:
    success: bool
    reason: Optional[str] = None
    target_info: Optional[dict] = None

    def __repr__(self):
        return f"ExecutionResult(success={self.success}, reason={self.reason})"
