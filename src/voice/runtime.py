"""Voice runtime coordinator for microphone capture and Vosk decoding."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from src.voice.audio_capture import AudioCaptureError, MicrophoneAudioCapture
from src.voice.speech_decoder import (
    FinalRecognition,
    VoskSpeechDecoder,
)

logger = logging.getLogger(__name__)


class VoiceRuntimeError(RuntimeError):
    """Raised for startup-time voice runtime failures."""


class VoiceRuntime:
    """Run the capture/decode loop and emit finalized recognition events."""

    def __init__(
        self,
        model_path: str,
        on_final: Callable[[FinalRecognition], None],
        on_runtime_error: Callable[[Exception], None],
        sample_rate: int = 16000,
    ) -> None:
        self._on_final = on_final
        self._on_runtime_error = on_runtime_error
        self._capture = MicrophoneAudioCapture(sample_rate=sample_rate)
        self._decoder = VoskSpeechDecoder(
            model_path=model_path, sample_rate=sample_rate
        )
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Start microphone capture and background decode loop."""
        if self._thread is not None:
            return

        try:
            self._capture.start()
        except AudioCaptureError as exc:
            raise VoiceRuntimeError(str(exc)) from exc

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="voice-runtime",
            daemon=True,
        )
        self._thread.start()
        logger.info("voice_recognizer_start status=ok")

    def stop(self) -> None:
        """Stop capture and decode loop."""
        self._stop_event.set()
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.join(timeout=2.0)
        self._capture.stop()
        logger.info("voice_recognizer_stop status=ok")

    def _run(self) -> None:
        try:
            while not self._stop_event.is_set():
                if not self._capture.is_active():
                    raise RuntimeError(
                        "Microphone input became unavailable at runtime. "
                        "Voice dispatch is disabled until restart."
                    )

                frame = self._capture.read(timeout=0.2)
                if frame is None:
                    continue

                payload, timestamp = frame
                result = self._decoder.accept_audio(payload, timestamp)
                if result is None:
                    continue
                self._on_final(result)
        except Exception as exc:
            if not self._stop_event.is_set():
                self._on_runtime_error(exc)
