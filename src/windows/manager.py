from dataclasses import dataclass
from typing import Optional, List
import win32gui
import win32con
import win32process
from src.actions.types import ActionPlan, ExecutionResult, KeystrokeAction, WindowAction


@dataclass
class WindowInfo:
    hwnd: int
    title: str
    process_id: int
    process_name: str


class WindowManager:
    def __init__(self):
        self._windows: List[WindowInfo] = []
        self._target_hwnd: Optional[int] = None

    def discover_windows(self, platform_id: str) -> List[WindowInfo]:
        self._windows = []

        def enum_callback(hwnd, _):
            if not win32gui.IsWindowVisible(hwnd):
                return

            title = win32gui.GetWindowText(hwnd)
            if not title:
                return

            try:
                _, process_id = win32process.GetWindowThreadProcessId(hwnd)
                handle = win32api.OpenProcess(
                    win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ,
                    False,
                    process_id,
                )
                process_name = win32process.GetModuleFileNameEx(handle, 0)
                win32api.CloseHandle(handle)
            except:
                process_name = ""

            self._windows.append(
                WindowInfo(
                    hwnd=hwnd,
                    title=title,
                    process_id=process_id,
                    process_name=process_name,
                )
            )

        win32gui.EnumWindows(enum_callback, None)
        return self._windows

    def find_platform_windows(self, platform_id: str) -> List[WindowInfo]:
        all_windows = self.discover_windows(platform_id)
        platform_keywords = {
            "ggpoker": ["ggpoker", "gg poker"],
            "pokerstars": ["pokerstars", "poker stars"],
            "coinerpoker": ["coinpoker", "coiner"],
            "unibet": ["unibet"],
        }

        keywords = platform_keywords.get(platform_id.lower(), [])
        matching = []

        for window in all_windows:
            title_lower = window.title.lower()
            for kw in keywords:
                if kw in title_lower:
                    matching.append(window)
                    break

        return matching

    def get_foreground_window(self) -> Optional[WindowInfo]:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None

        title = win32gui.GetWindowText(hwnd)
        try:
            _, process_id = win32process.GetWindowThreadProcessId(hwnd)
        except:
            process_id = 0

        return WindowInfo(
            hwnd=hwnd, title=title, process_id=process_id, process_name=""
        )

    def resolve_target(
        self, target_type: str, platform_id: str
    ) -> Optional[WindowInfo]:
        if target_type == "foreground":
            return self.get_foreground_window()
        elif target_type == "platform":
            windows = self.find_platform_windows(platform_id)
            return windows[0] if windows else None
        elif target_type == "most_recent":
            windows = self.find_platform_windows(platform_id)
            return windows[0] if windows else None

        return None

    def execute(self, plan: ActionPlan) -> ExecutionResult:
        for action in plan.actions:
            if isinstance(action, KeystrokeAction):
                from src.windows.dispatcher import KeystrokeDispatcher

                dispatcher = KeystrokeDispatcher()
                result = dispatcher.dispatch(action)
                return result
            elif isinstance(action, WindowAction):
                from src.windows.operations import WindowOperations

                ops = WindowOperations()
                result = ops.execute(action)
                return result

        return ExecutionResult(success=False, reason="No actions to execute")
