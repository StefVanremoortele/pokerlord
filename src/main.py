"""Application entry point."""

import logging
import os
import signal
import sys

# Ensure repo root is on the path when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from src.app_state import AppState
from src.commands.controller import CommandController
from src.config.key_binds import KeyBindStore
from src.config.store import ConfigStore
from src.gui.tray import TrayController

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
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
