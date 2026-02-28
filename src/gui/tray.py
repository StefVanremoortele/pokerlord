from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QObject
from src.config.profiles import PlatformProfiles


class TrayController(QObject):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.tray = QSystemTrayIcon()

        self._setup_tray()
        self._connect_signals()

    def _setup_tray(self):
        self.tray.setToolTip("Tablelord")

        menu = QMenu()

        self._listening_action = QAction("Start Listening", menu)
        self._listening_action.triggered.connect(self._toggle_listening)
        menu.addAction(self._listening_action)

        menu.addSeparator()

        platform_menu = menu.addMenu("Platform")
        self._platform_actions = {}
        for platform in PlatformProfiles.SUPPORTED:
            action = QAction(platform, platform_menu)
            action.triggered.connect(lambda checked, p=platform: self._set_platform(p))
            platform_menu.addAction(action)
            self._platform_actions[platform] = action

        menu.addSeparator()

        settings_action = QAction("Settings", menu)
        settings_action.triggered.connect(self._open_settings)
        menu.addAction(settings_action)

        menu.addSeparator()

        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.show()

    def _connect_signals(self):
        self.app.listening_changed.connect(self._on_listening_changed)
        self.app.status_changed.connect(self._on_status_changed)

    def _toggle_listening(self):
        self.app.toggle_listening()

    def _set_platform(self, platform: str):
        self.app.config_store.active_platform = platform
        self.app.config_store.save()

    def _open_settings(self):
        from src.gui.main_window import MainWindow

        if not hasattr(self, "_main_window") or self._main_window is None:
            self._main_window = MainWindow(self.app)
        self._main_window.show()
        self._main_window.raise_()
        self._main_window.activateWindow()

    def _on_listening_changed(self, listening: bool):
        if listening:
            self._listening_action.setText("Stop Listening")
            self.tray.setToolTip("Tablelord - Listening")
        else:
            self._listening_action.setText("Start Listening")
            self.tray.setToolTip("Tablelord")

    def _on_status_changed(self, status: str):
        if status == "error":
            self.tray.setToolTip("Tablelord - Error")
        elif status == "listening":
            self.tray.setToolTip("Tablelord - Listening")
        else:
            self.tray.setToolTip("Tablelord")

    def update_platform_menu(self, active_platform: str):
        for platform, action in self._platform_actions.items():
            action.setChecked(platform == active_platform)
