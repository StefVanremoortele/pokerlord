"""Cross-process keystroke dispatch."""

import ctypes
import logging
import time
from dataclasses import dataclass
from typing import Literal

import win32api
import win32con
import win32gui
import win32process

from src.actions.keystroke import KeystrokeAction
from src.windows.manager import WindowManager

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------


@dataclass
class ExecutionResult:
    """Outcome of a dispatch operation."""

    status: Literal["success", "failure", "rejected"]
    reason: str | None = None


# ---------------------------------------------------------------------------
# Virtual-key lookup
# ---------------------------------------------------------------------------

_VK_MAP: dict[str, int] = {
    "enter": win32con.VK_RETURN,
    "return": win32con.VK_RETURN,
    "space": win32con.VK_SPACE,
    "tab": win32con.VK_TAB,
    "escape": win32con.VK_ESCAPE,
    "esc": win32con.VK_ESCAPE,
    "backspace": win32con.VK_BACK,
    "delete": win32con.VK_DELETE,
    "f1": win32con.VK_F1,
    "f2": win32con.VK_F2,
    "f3": win32con.VK_F3,
    "f4": win32con.VK_F4,
    "f5": win32con.VK_F5,
    "f6": win32con.VK_F6,
    "f7": win32con.VK_F7,
    "f8": win32con.VK_F8,
    "f9": win32con.VK_F9,
    "f10": win32con.VK_F10,
    "f11": win32con.VK_F11,
    "f12": win32con.VK_F12,
}


def _get_vk_code(key: str) -> int | None:
    """Convert a key name or single character to a Windows virtual key code.

    Returns None if the key cannot be mapped.
    """
    lower = key.lower()
    if lower in _VK_MAP:
        return _VK_MAP[lower]
    # Single-character fallback via VkKeyScan
    if len(key) == 1:
        result = win32api.VkKeyScan(key)
        if result != -1:
            return result & 0xFF  # low byte = virtual key code
    return None


def _send_key(hwnd: int, key: str) -> None:
    """Send a single key to *hwnd* via foreground input."""
    vk = _get_vk_code(key)
    if vk is None:
        logger.warning("Unknown key %r — skipping.", key)
        return

    if _focus_window(hwnd):
        _release_modifiers()
        time.sleep(0.08)
        _send_input_key(vk)
        logger.debug(
            "Sent key %r (vk=0x%02X) to hwnd=%d via keybd_event.",
            key,
            vk,
            hwnd,
        )
    else:
        logger.warning(
            "Could not focus hwnd=%d — key %r not sent.",
            hwnd,
            key,
        )


def _focus_window(hwnd: int) -> bool:
    """Bring *hwnd* to foreground so hardware-like key events land there."""
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        shell_hwnd = win32gui.FindWindow("Shell_TrayWnd", None)
        cur_tid = win32api.GetCurrentThreadId()
        shell_tid = (
            win32process.GetWindowThreadProcessId(shell_hwnd)[0] if shell_hwnd else None
        )
        if shell_tid and shell_tid != cur_tid:
            ctypes.windll.user32.AttachThreadInput(shell_tid, cur_tid, True)
        try:
            win32gui.SetForegroundWindow(hwnd)
        finally:
            if shell_tid and shell_tid != cur_tid:
                ctypes.windll.user32.AttachThreadInput(shell_tid, cur_tid, False)

        return win32gui.GetForegroundWindow() == hwnd
    except Exception as exc:
        logger.warning("Could not focus hwnd=%d before key send: %s", hwnd, exc)
        return False


def _send_input_key(vk: int) -> None:
    """Send virtual key using keybd_event down/up."""
    win32api.keybd_event(vk, 0, 0, 0)
    time.sleep(0.02)
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)


def _release_modifiers() -> None:
    """Release common modifiers that may still be held from hotkeys."""
    modifier_vks = [win32con.VK_CONTROL, win32con.VK_SHIFT, win32con.VK_MENU]
    for vk in modifier_vks:
        state = win32api.GetAsyncKeyState(vk)
        if state & 0x8000:
            win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)


# ---------------------------------------------------------------------------
# Public dispatch entry point
# ---------------------------------------------------------------------------


def dispatch(action: KeystrokeAction, manager: WindowManager) -> ExecutionResult:
    """Resolve the target window and deliver keystrokes to it.

    Target resolution:
    - If ``action.target`` is set, use that hwnd directly.
    - If ``action.target`` is ``None``, use the currently active tracked
      window from *manager*.
    - If no active window is available, return a failure result.

    Args:
        action: The keystroke action to execute.
        manager: The shared WindowManager used for active-window lookup.

    Returns:
        ExecutionResult with status ``"success"`` or ``"failure"``.
    """
    # --- target resolution ---------------------------------------------------
    if action.target is not None:
        target_hwnd = action.target
        logger.debug("Dispatching to explicit target hwnd=%d.", target_hwnd)
    else:
        active = manager.get_active_window()
        if active is None:
            logger.warning("No active tracked window available for dispatch.")
            return ExecutionResult(
                status="failure",
                reason="No active tracked window. Focus a poker table first.",
            )
        target_hwnd = active.hwnd
        logger.debug(
            "Dispatching to active window: %r (hwnd=%d).", active.title, target_hwnd
        )

    # --- validate target is still alive --------------------------------------
    if not win32gui.IsWindow(target_hwnd):
        logger.warning("Target hwnd=%d is no longer a valid window.", target_hwnd)
        return ExecutionResult(
            status="failure",
            reason=f"Target window (hwnd={target_hwnd}) no longer exists.",
        )

    # --- send keystrokes -----------------------------------------------------
    for key in action.keystrokes:
        _send_key(target_hwnd, key)

    return ExecutionResult(status="success")
