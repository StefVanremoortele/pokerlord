"""Application entry point."""

import logging
import os
import signal
import sys

# Ensure repo root is on the path when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication

from src.app_state import AppState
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

    # --- Tray ----------------------------------------------------------------
    def quit_app() -> None:
        logger.info("Shutting down.")
        app.quit()

    tray = TrayController(app_state, quit_callback=quit_app)  # noqa: F841

    # Reflect initial state on tray (listener fires on future changes only)
    tray.update_state(app_state.status)

    # --- OS signal handling --------------------------------------------------
    signal.signal(signal.SIGINT, lambda s, f: quit_app())
    signal.signal(signal.SIGTERM, lambda s, f: quit_app())

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
