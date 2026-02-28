import win32gui
import win32con
from src.actions.types import WindowAction, ExecutionResult


class WindowOperations:
    OPERATIONS = {
        "focus": "focus_window",
        "bring_to_front": "bring_to_front",
        "minimize": "minimize_window",
        "maximize": "maximize_window",
        "restore": "restore_window",
        "close": "close_window",
    }

    def execute(self, action: WindowAction) -> ExecutionResult:
        op = action.operation
        if op not in self.OPERATIONS:
            return ExecutionResult(success=False, reason=f"Unknown operation: {op}")

        target_hwnd = self._resolve_target(action.target)
        if not target_hwnd:
            return ExecutionResult(success=False, reason="No target window found")

        method_name = self.OPERATIONS[op]
        method = getattr(self, method_name)

        try:
            result = method(target_hwnd, action.params)
            return ExecutionResult(success=result, target_info={"hwnd": target_hwnd})
        except Exception as e:
            return ExecutionResult(success=False, reason=str(e))

    def _resolve_target(self, target: str) -> int:
        if target == "foreground":
            return win32gui.GetForegroundWindow()
        return win32gui.GetForegroundWindow()

    def focus_window(self, hwnd: int, params: dict) -> bool:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True

    def bring_to_front(self, hwnd: int, params: dict) -> bool:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True

    def minimize_window(self, hwnd: int, params: dict) -> bool:
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
        return True

    def maximize_window(self, hwnd: int, params: dict) -> bool:
        win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
        return True

    def restore_window(self, hwnd: int, params: dict) -> bool:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        return True

    def close_window(self, hwnd: int, params: dict) -> bool:
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return True
