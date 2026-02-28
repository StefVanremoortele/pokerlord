from PyQt6.QtCore import QObject, pyqtSignal, QThread
from vosk import Model, KaldiRecognizer
import json
from typing import Optional
import os


class TextEvent:
    def __init__(
        self,
        partial_text: Optional[str] = None,
        final_text: Optional[str] = None,
        confidence: Optional[float] = None,
        timestamp: float = 0,
    ):
        self.partial_text = partial_text
        self.final_text = final_text
        self.confidence = confidence
        self.timestamp = timestamp


class SpeechDecoder(QObject):
    partial_text = pyqtSignal(str)
    final_text = pyqtSignal(str)
    error = pyqtSignal(str)
    state_changed = pyqtSignal(str)

    def __init__(self, model_path: Optional[str] = None, sample_rate: int = 16000):
        super().__init__()
        self.model_path = model_path or self._find_default_model()
        self.sample_rate = sample_rate
        self._model: Optional[Model] = None
        self._recognizer: Optional[KaldiRecognizer] = None
        self._ready = False

    def _find_default_model_path(self) -> Optional[str]:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        model_dir = os.path.join(base_dir, "models")
        if os.path.exists(model_dir):
            for item in os.listdir(model_dir):
                item_path = os.path.join(model_dir, item)
                if os.path.isdir(item_path):
                    if os.path.exists(os.path.join(item_path, "model.conf")):
                        return item_path
        return None

    def _find_default_model(self) -> str:
        path = self._find_default_model_path()
        if path:
            return path
        return ""

    def initialize(self, model_path: Optional[str] = None) -> bool:
        if model_path:
            self.model_path = model_path

        if not self.model_path:
            self.error.emit("No Vosk model path specified")
            return False

        if not os.path.exists(self.model_path):
            self.error.emit(f"Model path does not exist: {self.model_path}")
            return False

        try:
            self._model = Model(self.model_path)
            self._recognizer = KaldiRecognizer(self._model, self.sample_rate)
            self._ready = True
            self.state_changed.emit("ready")
            return True
        except Exception as e:
            self.error.emit(f"Failed to initialize Vosk model: {e}")
            return False

    def process_audio(self, audio_data: bytes) -> None:
        if not self._ready or not self._recognizer:
            return

        if self._recognizer.AcceptWaveform(audio_data):
            result = json.loads(self._recognizer.Result())
            if result.get("text"):
                text = result["text"].strip()
                if text:
                    self.final_text.emit(text)
        else:
            partial = json.loads(self._recognizer.PartialResult())
            if partial.get("partial"):
                self.partial_text.emit(partial["partial"])

    def reset(self) -> None:
        if self._recognizer:
            self._recognizer.Reset()

    def shutdown(self) -> None:
        self._ready = False
        self._recognizer = None
        self._model = None

    @property
    def is_ready(self) -> bool:
        return self._ready
