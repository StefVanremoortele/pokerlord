from PyQt6.QtCore import QObject, pyqtSignal, QThread
import numpy as np
import sounddevice as sd
from typing import Optional


class AudioFrame:
    def __init__(self, data: bytes, timestamp: float):
        self.data = data
        self.timestamp = timestamp


class AudioCapture(QObject):
    frame_ready = pyqtSignal(AudioFrame)
    error = pyqtSignal(str)
    state_changed = pyqtSignal(str)

    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        super().__init__()
        self.sample_rate = sample_rate
        self.channels = channels
        self._stream: Optional[sd.InputStream] = None
        self._running = False
        self._callback_idx: Optional[int] = None

    def initialize(self) -> bool:
        try:
            sd.check_input_settings(
                samplerate=self.sample_rate, channels=self.channels, dtype=np.int16
            )
            return True
        except sd.PortAudioError as e:
            self.error.emit(f"Audio device error: {e}")
            return False

    def start(self) -> bool:
        if self._running:
            return True

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.int16,
                blocksize=1024,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._running = True
            self.state_changed.emit("running")
            return True
        except sd.PortAudioError as e:
            self.error.emit(f"Failed to start audio capture: {e}")
            return False

    def stop(self) -> None:
        if not self._running:
            return

        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        self._running = False
        self.state_changed.emit("stopped")

    def _audio_callback(
        self, indata: np.ndarray, frames: int, time, status: sd.CallbackFlags
    ):
        if status:
            self.error.emit(f"Audio callback status: {status}")

        audio_bytes = indata.tobytes()
        frame = AudioFrame(audio_bytes, time.currentTime)
        self.frame_ready.emit(frame)

    def is_running(self) -> bool:
        return self._running
