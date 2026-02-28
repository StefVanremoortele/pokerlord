import time
import win32gui
import win32con
import win32api
from src.actions.types import KeystrokeAction, ExecutionResult


class KeystrokeDispatcher:
    def __init__(self):
        self._key_map = self._build_key_map()

    def _build_key_map(self):
        return {
            "a": win32con.VK_A,
            "b": win32con.VK_B,
            "c": win32con.VK_C,
            "d": win32con.VK_D,
            "e": win32con.VK_E,
            "f": win32con.VK_F,
            "g": win32con.VK_G,
            "h": win32con.VK_H,
            "i": win32con.VK_I,
            "j": win32con.VK_J,
            "k": win32con.VK_K,
            "l": win32con.VK_L,
            "m": win32con.VK_M,
            "n": win32con.VK_N,
            "o": win32con.VK_O,
            "p": win32con.VK_P,
            "q": win32con.VK_Q,
            "r": win32con.VK_R,
            "s": win32con.VK_S,
            "t": win32con.VK_T,
            "u": win32con.VK_U,
            "v": win32con.VK_V,
            "w": win32con.VK_W,
            "x": win32con.VK_X,
            "y": win32con.VK_Y,
            "z": win32con.VK_Z,
            "0": win32con.VK_0,
            "1": win32con.VK_1,
            "2": win32con.VK_2,
            "3": win32con.VK_3,
            "4": win32con.VK_4,
            "5": win32con.VK_5,
            "6": win32con.VK_6,
            "7": win32con.VK_7,
            "8": win32con.VK_8,
            "9": win32con.VK_9,
        }

    def dispatch(self, action: KeystrokeAction) -> ExecutionResult:
        if not action.keystrokes:
            return ExecutionResult(success=False, reason="No keystrokes to dispatch")

        target_hwnd = self._get_target_hwnd(action.target)
        if not target_hwnd:
            return ExecutionResult(success=False, reason="No target window found")

        try:
            self._focus_window(target_hwnd)
            time.sleep(0.05)

            for key in action.keystrokes:
                self._send_key(key)
                time.sleep(0.02)

            return ExecutionResult(success=True, target_info={"hwnd": target_hwnd})

        except Exception as e:
            return ExecutionResult(success=False, reason=str(e))

    def _get_target_hwnd(self, target: str) -> int:
        if target == "foreground":
            return win32gui.GetForegroundWindow()
        return win32gui.GetForegroundWindow()

    def _focus_window(self, hwnd: int) -> None:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        win32gui.SetFocus(hwnd)

    def _send_key(self, key: str) -> None:
        vk = self._key_map.get(key.lower())
        if not vk:
            return

        win32api.keybd_event(vk, 0, 0, 0)
        time.sleep(0.01)
        win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)
