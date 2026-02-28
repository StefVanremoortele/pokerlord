import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QObject, pyqtSignal
from src.gui.tray import TrayController
from src.config.store import ConfigStore
from src.voice.audio_capture import AudioCapture
from src.voice.speech_decoder import SpeechDecoder
from src.commands.controller import CommandController
from src.actions.planner import ActionPlanner
from src.windows.manager import WindowManager


class AppState:
    def __init__(self):
        self.status = "idle"
        self.listening = False
        self.config_loaded = False
        self.decoder_ready = False
        self.error_message = None


class TablelordApp(QObject):
    status_changed = pyqtSignal(str)
    listening_changed = pyqtSignal(bool)
    text_recognized = pyqtSignal(str)
    action_executed = pyqtSignal(str, bool)

    def __init__(self):
        super().__init__()
        self.state = AppState()
        self.config_store = ConfigStore()
        self.window_manager = WindowManager()
        self.audio_capture = AudioCapture()
        self.speech_decoder = SpeechDecoder()
        self.command_controller = CommandController()
        self.action_planner = ActionPlanner(self.config_store, self.window_manager)
        self.tray = None

        self._connect_signals()

    def _connect_signals(self):
        self.speech_decoder.final_text.connect(self._on_final_text)
        self.audio_capture.error.connect(self._on_audio_error)
        self.speech_decoder.error.connect(self._on_decoder_error)
        self.audio_capture.frame_ready.connect(self._on_audio_frame)

    def _on_audio_frame(self, frame):
        self.speech_decoder.process_audio(frame.data)

    def _on_final_text(self, text: str):
        self.text_recognized.emit(text)
        intent = self.command_controller.parse(text)
        if intent:
            plan = self.action_planner.create_plan(intent)
            if plan:
                result = self.window_manager.execute(plan)
                self.action_executed.emit(intent.name, result.success)

    def _on_audio_error(self, error: str):
        self.state.error_message = error
        self.state.status = "error"
        self.status_changed.emit("error")

    def _on_decoder_error(self, error: str):
        self.state.error_message = error
        self.state.status = "error"
        self.status_changed.emit("error")

    def start(self):
        if self.config_store.load():
            self.state.config_loaded = True

        if self.speech_decoder.initialize():
            self.state.decoder_ready = True

        self.state.status = "idle"
        self.status_changed.emit("idle")

    def set_listening(self, enabled: bool):
        self.state.listening = enabled
        self.listening_changed.emit(enabled)

        if enabled:
            self.state.status = "listening"
            self.status_changed.emit("listening")
            self.audio_capture.start()
        else:
            self.state.status = "idle"
            self.status_changed.emit("idle")
            self.audio_capture.stop()

    def toggle_listening(self):
        self.set_listening(not self.state.listening)

    def quit(self):
        self.audio_capture.stop()
        self.speech_decoder.shutdown()
        sys.exit(0)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Tablelord")
    app.setQuitOnLastWindowClosed(False)

    tablelord = TablelordApp()
    tablelord.start()

    tray = TrayController(tablelord)
    tablelord.tray = tray

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
