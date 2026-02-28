"""Application entry point."""

import ctypes
import logging
import os
import signal
import sys


# Ensure repo root is on the path when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

import keyboard

from src.app_state import AppState
from src.commands.controller import CommandController
from src.config.key_binds import KeyBindStore
from src.config.store import ConfigStore
from src.gui.tray import TrayController

# from src.gui.widgets.window_picker import WindowPicker # No longer needed
from src.windows.manager import list_windows, list_monitors, MonitorInfo
from src.windows.operations import tile_windows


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

    # --- Tiling Pipeline -----------------------------------------------------
    def tile_windows_pipeline(monitor: MonitorInfo) -> None:
        try:
            active_platform_ids = config_store.get("active_platforms", [])
            if not active_platform_ids:
                logger.warning("No 'active_platforms' set in config.")
                return

            all_windows_to_tile = []
            platforms = config_store.get("platforms", {})

            for platform_id in active_platform_ids:
                platform_config = platforms.get(platform_id)
                if not platform_config:
                    logger.warning(f"No config found for platform '{platform_id}'.")
                    continue

                substring = platform_config.get("window_title_substring")
                if not substring:
                    logger.warning(
                        f"Platform '{platform_id}' has no 'window_title_substring' set."
                    )
                    continue

                windows = list_windows(title_substring=substring)
                all_windows_to_tile.extend(windows)
                logger.debug(
                    f"Found {len(windows)} windows for platform '{platform_id}' "
                    f"with substring '{substring}'."
                )

            if not all_windows_to_tile:
                logger.info("No visible windows found for any active platform.")
                return

            # Remove duplicates in case substrings overlap
            hwnds = sorted(list(set(w.hwnd for w in all_windows_to_tile)))

            logger.debug(
                f"Auto-tiling {len(hwnds)} total windows on {monitor.device_name}."
            )
            tile_windows(monitor, hwnds)

        except Exception as exc:
            logger.error("Tiling pipeline failed: %s", exc)
            app_state.set_error("Tiling", exc)

    # --- Hotkey Registration -------------------------------------------------
    def on_tile_hotkey() -> None:
        logger.debug("Tiling hotkey pressed.")
        try:
            tiling_config = config_store.get("tiling", {})
            monitor_index = tiling_config.get("hotkey_monitor_index", 0)

            target_monitor = next(
                (m for m in list_monitors() if m.index == monitor_index), None
            )

            if target_monitor:
                tile_windows_pipeline(target_monitor)
            else:
                logger.warning(
                    f"No monitor found with index {monitor_index} for tiling."
                )
        except Exception as exc:
            logger.error(f"Error during hotkey-triggered tiling: {exc}")
            app_state.set_error("Tiling Hotkey", exc)

    try:
        global_binds = key_bind_store.get("global", {})
        tile_hotkey = global_binds.get("tile_windows")
        if tile_hotkey:
            keyboard.add_hotkey(tile_hotkey, on_tile_hotkey)
            logger.info(f"Registered tiling hotkey: {tile_hotkey}")
    except Exception as exc:
        logger.error(f"Failed to register hotkeys: {exc}")
        app_state.set_error("Hotkey Registration", exc)

    # --- Debug callback for tray ---------------------------------------------
    def debug_command(text: str) -> None:
        if command_controller is None:
            logger.warning(
                "Debug command ignored — CommandController failed to initialize."
            )
            return
        command_controller.process_text(text)

    # --- Tray ----------------------------------------------------------------
    def quit_app() -> None:
        logger.info("Shutting down.")
        app.quit()

    tray = TrayController(  # noqa: F841
        app_state,
        quit_callback=quit_app,
        debug_command_callback=debug_command,
        tile_windows_callback=tile_windows_pipeline,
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
