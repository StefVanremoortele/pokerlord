from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QTextEdit,
    QGroupBox,
    QLineEdit,
    QFormLayout,
    QMessageBox,
    QFileDialog,
)
from PyQt6.QtCore import Qt
from src.config.profiles import PlatformProfiles


class MainWindow(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setWindowTitle("Tablelord Settings")
        self.setMinimumSize(600, 400)

        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        layout = QVBoxLayout()

        status_group = self._create_status_group()
        layout.addWidget(status_group)

        platform_group = self._create_platform_group()
        layout.addWidget(platform_group)

        vosk_group = self._create_vosk_group()
        layout.addWidget(vosk_group)

        log_group = self._create_log_group()
        layout.addWidget(log_group)

        self.setLayout(layout)

    def _create_status_group(self) -> QGroupBox:
        group = QGroupBox("Status")
        layout = QFormLayout()

        self.status_label = QLabel("Idle")
        layout.addRow("State:", self.status_label)

        self.listening_label = QLabel("Off")
        layout.addRow("Listening:", self.listening_label)

        self.decoder_label = QLabel("Not Ready")
        layout.addRow("Decoder:", self.decoder_label)

        group.setLayout(layout)
        return group

    def _create_platform_group(self) -> QGroupBox:
        group = QGroupBox("Platform")
        layout = QFormLayout()

        self.platform_combo = QComboBox()
        self.platform_combo.addItems(PlatformProfiles.SUPPORTED)
        self.platform_combo.currentTextChanged.connect(self._on_platform_changed)
        layout.addRow("Active Platform:", self.platform_combo)

        group.setLayout(layout)
        return group

    def _create_vosk_group(self) -> QGroupBox:
        group = QGroupBox("Voice Recognition")
        layout = QFormLayout()

        self.model_path_edit = QLineEdit()
        self.model_path_edit.setPlaceholderPath("Path to Vosk model")
        layout.addRow("Model Path:", self.model_path_edit)

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_model)
        layout.addRow("", browse_btn)

        test_btn = QPushButton("Test Microphone")
        test_btn.clicked.connect(self._test_microphone)
        layout.addRow("", test_btn)

        group.setLayout(layout)
        return group

    def _create_log_group(self) -> QGroupBox:
        group = QGroupBox("Activity Log")
        layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        layout.addWidget(self.log_text)

        clear_btn = QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log_text.clear)
        layout.addWidget(clear_btn)

        group.setLayout(layout)
        return group

    def _load_settings(self):
        platform = self.app.config_store.active_platform
        self.platform_combo.setCurrentText(platform)

        model_path = self.app.config_store.get("vosk_model_path", "")
        self.model_path_edit.setText(model_path)

        self._update_status()

    def _update_status(self):
        self.status_label.setText(self.app.state.status)
        self.listening_label.setText("On" if self.app.state.listening else "Off")
        self.decoder_label.setText(
            "Ready" if self.app.state.decoder_ready else "Not Ready"
        )

    def _on_platform_changed(self, platform: str):
        self.app.config_store.active_platform = platform
        self.app.config_store.save()
        self._log(f"Platform changed to: {platform}")

    def _browse_model(self):
        from PyQt6.QtWidgets import QFileDialog

        path = QFileDialog.getExistingDirectory(self, "Select Vosk Model Directory")
        if path:
            self.model_path_edit.setText(path)
            self.app.config_store.set("vosk_model_path", path)
            self.app.config_store.save()
            self._log(f"Model path set to: {path}")

    def _test_microphone(self):
        self._log("Testing microphone...")
        success = self.app.audio_capture.initialize()
        if success:
            self._log("Microphone test successful")
            QMessageBox.information(self, "Test", "Microphone is working!")
        else:
            self._log("Microphone test failed")
            QMessageBox.warning(self, "Test", "Microphone test failed")

    def _log(self, message: str):
        self.log_text.append(f"> {message}")
