"""Application entry point."""

import ctypes
import logging
import os
import signal
import sys


# Ensure repo root is on the path when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import QApplication

import keyboard

from src.app_state import AppState
from src.actions.planner import plan_command
from src.commands.controller import CommandController
from src.commands.action_panel import ActionPanelCommandInvoker
from src.config.key_binds import KeyBindStore
from src.config.store import ConfigStore
from src.gui.tray import TrayController
from src.gui.widgets.active_window_border import ActiveWindowBorder

# from src.gui.widgets.window_picker import WindowPicker # No longer needed
from src.services.tiling import TilingService
from src.windows.dispatcher import dispatch as dispatch_keystroke
from src.windows.manager import list_windows, list_monitors, MonitorInfo
from src.windows.operations import cycle_next, cycle_prev, tile_windows


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    # --- DPI Awareness -------------------------------------------------------
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        # Fallback for older Windows or non-Windows systems
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    app = QApplication(sys.argv)

    app.setApplicationName("Tablelord")
    app.setQuitOnLastWindowClosed(False)

    app_state = AppState()

    # --- ConfigStore ---------------------------------------------------------
    config_store = ConfigStore()  # noqa: F841
    try:
        config_store.load()
        app_state.set_idle()
    except Exception as exc:
        app_state.set_error("ConfigStore", exc)

    # --- KeyBindStore --------------------------------------------------------
    key_bind_store = KeyBindStore()  # noqa: F841
    try:
        key_bind_store.load()
    except Exception as exc:
        app_state.set_error("KeyBindStore", exc)

    # --- CommandController ----------------------------------------------------
    command_controller: CommandController | None = None
    try:
        command_controller = CommandController()
    except Exception as exc:
        app_state.set_error("CommandController", exc)

    # --- Active window border overlay ----------------------------------------
    active_border = ActiveWindowBorder(config_store, app_state.window_manager)

    # --- Tiling Service ------------------------------------------------------
    tiling_service = TilingService(config_store, app_state.window_manager)

    action_panel_invoker: ActionPanelCommandInvoker | None = None
    if command_controller is not None:
        action_panel_invoker = ActionPanelCommandInvoker(
            command_controller=command_controller,
            tiling_service=tiling_service,
            window_manager=app_state.window_manager,
            active_border=active_border,
        )

    # --- Hotkey relay ---------------------------------------------------------
    # The keyboard library fires callbacks on its own background thread.
    # Calling Win32 APIs (SetForegroundWindow, AttachThreadInput) or Qt widget
    # methods from that thread is unsafe.  We use a QObject with pyqtSignals
    # so that Qt automatically delivers the work to the main thread via the
    # event loop (queued connection), keeping the hook thread free.

    class _HotkeyRelay(QObject):
        tile = pyqtSignal()
        cycle_fwd = pyqtSignal()
        cycle_bwd = pyqtSignal()
        test_fold = pyqtSignal()

    relay = _HotkeyRelay()

    @relay.tile.connect
    def _do_tile() -> None:
        logger.debug("Tiling hotkey pressed.")
        try:
            tiling_service.tile_windows_for_active_platforms()
        except Exception as exc:
            logger.error("Error during tiling: %s", exc)
            app_state.set_error("Tiling Hotkey", exc)

    @relay.cycle_fwd.connect
    def _do_cycle_next() -> None:
        logger.debug("Cycle-next hotkey pressed.")
        try:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            hwnd = cycle_next(app_state.window_manager)
            if hwnd is not None:
                active_border.set_target(hwnd)
        except Exception as exc:
            logger.error("Error during cycle-next: %s", exc)

    @relay.cycle_bwd.connect
    def _do_cycle_prev() -> None:
        logger.debug("Cycle-prev hotkey pressed.")
        try:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            hwnd = cycle_prev(app_state.window_manager)
            if hwnd is not None:
                active_border.set_target(hwnd)
        except Exception as exc:
            logger.error("Error during cycle-prev: %s", exc)

    @relay.test_fold.connect
    def _do_test_fold() -> None:
        logger.debug("Test fold hotkey pressed.")
        try:
            debug_command("fold")
        except Exception as exc:
            logger.error("Error during test fold command dispatch: %s", exc)

    try:
        global_binds = key_bind_store.get("global", {})

        tile_hotkey = global_binds.get("tile_windows")
        if tile_hotkey:
            keyboard.add_hotkey(tile_hotkey, relay.tile.emit)
            logger.info("Registered tiling hotkey: %s", tile_hotkey)

        cycle_next_key = global_binds.get("cycle_next")
        if cycle_next_key:
            keyboard.add_hotkey(cycle_next_key, relay.cycle_fwd.emit)
            logger.info("Registered cycle-next hotkey: %s", cycle_next_key)

        cycle_prev_key = global_binds.get("cycle_prev")
        if cycle_prev_key:
            keyboard.add_hotkey(cycle_prev_key, relay.cycle_bwd.emit)
            logger.info("Registered cycle-prev hotkey: %s", cycle_prev_key)

        keyboard.add_hotkey("ctrl+q", relay.test_fold.emit)
        logger.info("Registered test fold hotkey: ctrl+q")

    except Exception as exc:
        logger.error("Failed to register hotkeys: %s", exc)
        app_state.set_error("Hotkey Registration", exc)

    # --- Debug callback for tray ---------------------------------------------
    def debug_command(text: str) -> None:
        if command_controller is None:
            logger.warning(
                "Debug command ignored — CommandController failed to initialize."
            )
            return

        intent = command_controller.process_text(text)
        if intent is None:
            logger.info("Debug command rejected: %r", text)
            return

        windows = tiling_service.list_active_platform_windows()
        app_state.window_manager.update_windows(windows)

        action = plan_command(intent, app_state.window_manager, key_bind_store)
        if action is None:
            logger.warning(
                "Debug command could not be planned: intent=%s raw_text=%r",
                intent.intent_name,
                text,
            )
            return

        result = dispatch_keystroke(action, app_state.window_manager)
        logger.info(
            "Debug command dispatched: intent=%s status=%s reason=%s",
            intent.intent_name,
            result.status,
            result.reason,
        )

    def action_command(command_id: str, confirmation_state: str):
        if action_panel_invoker is None:
            logger.warning(
                "Action command ignored — ActionPanelCommandInvoker not initialized."
            )
            return None
        return action_panel_invoker.invoke(
            command_id=command_id,
            confirmation_state=confirmation_state,
            actor_id="tray_user",
        )

    # --- Tray ----------------------------------------------------------------
    def quit_app() -> None:
        logger.info("Shutting down.")
        app.quit()

    tray = TrayController(
        app_state,
        config_store,
        tiling_service=tiling_service,
        quit_callback=quit_app,
        debug_command_callback=debug_command,
        action_commands=(
            command_controller.get_action_panel_catalog()
            if command_controller is not None
            else []
        ),
        action_command_callback=action_command,
    )

    # Reflect initial state on tray (listener fires on future changes only)
    tray.update_state(app_state.status)

    # --- OS signal handling --------------------------------------------------
    signal.signal(signal.SIGINT, lambda s, f: quit_app())
    signal.signal(signal.SIGTERM, lambda s, f: quit_app())

    # Periodically yield to Python so it can deliver pending signals.
    # Without this, app.exec() never returns control to the interpreter
    # and Ctrl+C from the terminal is silently ignored.
    signal_timer = QTimer()  # noqa: F841
    signal_timer.start(500)
    signal_timer.timeout.connect(lambda: None)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
