"""System tray controller."""

import logging
import os

from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QApplication, QInputDialog, QMenu, QSystemTrayIcon

from src.windows.manager import list_monitors, MonitorInfo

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
    def __init__(
        self,
        app_state,
        quit_callback,
        debug_command_callback=None,
        tile_windows_callback=None,
    ) -> None:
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
        tile_windows_callback:
            Optional one-argument callable invoked with MonitorInfo when
            the user selects a monitor to tile windows on.
        """
        self._quit_callback = quit_callback
        self._debug_command_callback = debug_command_callback
        self._tile_windows_callback = tile_windows_callback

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

        if self._tile_windows_callback is not None:
            tile_menu = menu.addMenu("Tile Windows")
            # Clear and populate the submenu when the parent menu is about to show
            menu.aboutToShow.connect(lambda: self._populate_tile_menu(tile_menu))

        if self._debug_command_callback is not None:
            debug_action = menu.addAction("Debug Command\u2026")
            debug_action.triggered.connect(self._on_debug_command)
            menu.addSeparator()

        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self._on_quit)

        return status_action, menu

    def _populate_tile_menu(self, tile_menu: QMenu) -> None:
        """Clear and refill the tiling submenu with current monitors."""
        tile_menu.clear()

        try:
            monitors = list_monitors()
        except Exception as exc:
            logger.error("Failed to enumerate monitors: %s", exc)
            err_action = tile_menu.addAction("Error enumerating monitors")
            err_action.setEnabled(False)
            return

        if not monitors:
            no_mon_action = tile_menu.addAction("No monitors found")
            no_mon_action.setEnabled(False)
            return

        for monitor in monitors:
            # e.g., "Monitor 0 (\\.\DISPLAY1)"
            label = f"Monitor {monitor.index} ({monitor.device_name})"
            action = tile_menu.addAction(label)
            # Use a closure or functools.partial to capture the monitor object correctly
            action.triggered.connect(
                lambda checked, m=monitor: self._on_tile_monitor_selected(m)
            )

    def _on_tile_monitor_selected(self, monitor: MonitorInfo) -> None:
        """User selected a monitor to tile windows on."""
        logger.debug("Tile monitor selected: %s", monitor.device_name)
        if self._tile_windows_callback:
            self._tile_windows_callback(monitor)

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
