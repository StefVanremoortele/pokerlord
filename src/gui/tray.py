"""System tray controller."""

import logging
import os

from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QInputDialog,
    QMenu,
    QMessageBox,
    QSystemTrayIcon,
)

from src.services.tiling import TilingService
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
        config_store,
        tiling_service: TilingService,
        quit_callback,
        debug_command_callback=None,
        action_commands: list | None = None,
        action_command_callback=None,
    ) -> None:
        """
        Parameters
        ----------
        app_state:
            Instance of AppState; TrayController registers itself as a listener.
        config_store:
            Instance of ConfigStore for reading application settings.
        tiling_service:
            The service for tiling windows.
        quit_callback:
            Zero-argument callable invoked when the user selects Quit.
        debug_command_callback:
            Optional one-argument callable invoked with user-entered text
            when the "Debug Command..." menu item is activated.  If ``None``
            the menu item is omitted.
        """
        self._config_store = config_store
        self._tiling_service = tiling_service
        self._quit_callback = quit_callback
        self._debug_command_callback = debug_command_callback
        self._action_commands = action_commands or []
        self._action_command_callback = action_command_callback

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

        tile_menu = menu.addMenu("Tile Windows")
        menu.aboutToShow.connect(lambda: self._populate_tile_menu(tile_menu))

        if self._debug_command_callback is not None:
            debug_action = menu.addAction("Debug Command\u2026")
            debug_action.triggered.connect(self._on_debug_command)
            menu.addSeparator()

        if self._action_command_callback is not None and self._action_commands:
            commands_menu = menu.addMenu("Commands")
            self._populate_commands_menu(commands_menu)
            menu.addSeparator()

        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self._on_quit)

        return status_action, menu

    def _populate_commands_menu(self, commands_menu: QMenu) -> None:
        commands_menu.clear()
        for command in self._action_commands:
            label = command.label
            action = commands_menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, cmd=command: self._on_action_command_selected(cmd)
            )

    def _populate_tile_menu(self, tile_menu: QMenu) -> None:
        """Clear and refill the tiling submenu with current monitors."""
        tile_menu.clear()

        try:
            all_monitors = list_monitors()
            tiling_config = self._config_store.get("tiling", {})
            active_indices = tiling_config.get("active_monitor_indices")

            monitors = all_monitors
            if active_indices and isinstance(active_indices, list):
                monitors = [m for m in all_monitors if m.index in active_indices]

        except Exception as exc:
            logger.error("Failed to enumerate monitors: %s", exc)
            err_action = tile_menu.addAction("Error enumerating monitors")
            err_action.setEnabled(False)
            return

        if not monitors:
            no_mon_action = tile_menu.addAction("No active monitors configured")
            no_mon_action.setEnabled(False)
            return

        for monitor in monitors:
            label = f"Monitor {monitor.index} ({monitor.device_name})"
            action = tile_menu.addAction(label)
            action.triggered.connect(
                lambda checked, m=monitor: self._on_tile_monitor_selected(m)
            )

    def _on_tile_monitor_selected(self, monitor: MonitorInfo) -> None:
        """User selected a monitor to tile windows on."""
        logger.debug("Tile monitor selected: %s", monitor.device_name)
        self._tiling_service.tile_windows_for_active_platforms()

    def _on_debug_command(self) -> None:
        text, accepted = QInputDialog.getText(
            None, "Debug Command", "Enter command text:"
        )
        if accepted and text:
            logger.debug("Debug trigger fired with text=%r", text)
            self._debug_command_callback(text)

    def _on_action_command_selected(self, command) -> None:
        if self._action_command_callback is None:
            return

        confirmation_state = "not_required"
        if command.requires_confirmation:
            reply = QMessageBox.question(
                None,
                "Confirm Command",
                f"Run '{command.label}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                confirmation_state = "dismissed"
            else:
                confirmation_state = "confirmed"

        if confirmation_state != "dismissed":
            self._show_command_feedback("pending", f"Running: {command.label}")
        result = self._action_command_callback(command.command_id, confirmation_state)
        if result is None:
            self._show_command_feedback(
                "failure",
                "Failed: command handler unavailable. Next: restart the app and retry.",
            )
            return
        self._show_command_feedback(result.status, result.message)

    def _show_command_feedback(self, status: str, message: str) -> None:
        if status == "pending":
            self._status_action.setText("Status: Command running")
            self._tray.setToolTip(f"Tablelord — {message}")
            self._tray.showMessage(
                "Action Command", message, QSystemTrayIcon.MessageIcon.NoIcon
            )
            return

        title = "Action Command"
        icon = QSystemTrayIcon.MessageIcon.NoIcon
        if status == "success":
            self._status_action.setText("Status: Command succeeded")
            icon = QSystemTrayIcon.MessageIcon.Information
        elif status == "cancelled":
            self._status_action.setText("Status: Command cancelled")
            icon = QSystemTrayIcon.MessageIcon.Warning
        else:
            self._status_action.setText("Status: Command failed")
            icon = QSystemTrayIcon.MessageIcon.Critical

        self._tray.setToolTip(f"Tablelord — {message}")
        self._tray.showMessage(title, message, icon)

    def _on_quit(self) -> None:
        logger.info("Quit requested from tray.")
        self._quit_callback()
