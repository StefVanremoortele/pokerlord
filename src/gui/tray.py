"""System tray controller."""

import logging
import os

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QInputDialog, QMenu, QSystemTrayIcon

logger = logging.getLogger(__name__)

ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
ICON_PATH = os.path.join(ASSETS_DIR, "tableninja.ico")

STATUS_LABELS = {
    "idle": "Status: Idle",
    "error": "Status: Error",
}

TOOLTIPS = {
    "idle": "Tablelord — Idle",
    "error": "Tablelord — Error (check logs)",
}


class TrayController:
    def __init__(self, app_state, quit_callback, debug_command_callback=None) -> None:
        """
        Parameters
        ----------
        app_state:
            Instance of AppState; TrayController registers itself as a listener.
        quit_callback:
            Zero-argument callable invoked when the user selects Quit.
        debug_command_callback:
            Optional one-argument callable invoked with user-entered text
            when the "Debug Command..." menu item is activated.  If ``None``
            the menu item is omitted.
        """
        self._quit_callback = quit_callback
        self._debug_command_callback = debug_command_callback

        icon = self._load_icon()
        self._tray = QSystemTrayIcon(icon)
        self._tray.setToolTip(TOOLTIPS["idle"])

        self._status_action, menu = self._build_menu()
        self._tray.setContextMenu(menu)
        self._tray.show()

        app_state.add_listener(self.update_state)
        logger.info("TrayController ready.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_state(self, status: str) -> None:
        """Update tray tooltip and status label to reflect new app state."""
        label = STATUS_LABELS.get(status, f"Status: {status}")
        tooltip = TOOLTIPS.get(status, f"Tablelord — {status}")
        self._status_action.setText(label)
        self._tray.setToolTip(tooltip)
        logger.debug("Tray updated to state=%s", status)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_icon(self) -> QIcon:
        if os.path.exists(ICON_PATH):
            return QIcon(ICON_PATH)
        logger.warning("Icon not found at %s — using blank icon.", ICON_PATH)
        return QIcon()

    def _build_menu(self) -> tuple:
        menu = QMenu()

        status_action = menu.addAction(STATUS_LABELS["idle"])
        status_action.setEnabled(False)

        menu.addSeparator()

        if self._debug_command_callback is not None:
            debug_action = menu.addAction("Debug Command\u2026")
            debug_action.triggered.connect(self._on_debug_command)
            menu.addSeparator()

        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self._on_quit)

        return status_action, menu

    def _on_debug_command(self) -> None:
        text, accepted = QInputDialog.getText(
            None, "Debug Command", "Enter command text:"
        )
        if accepted and text:
            logger.debug("Debug trigger fired with text=%r", text)
            self._debug_command_callback(text)

    def _on_quit(self) -> None:
        logger.info("Quit requested from tray.")
        self._quit_callback()
