"""Voice runtime coordinator for microphone capture and Vosk decoding."""

from __future__ import annotations

import logging
import math
import struct
import threading
import time
from collections.abc import Callable

from src.voice.audio_capture import AudioCaptureError, MicrophoneAudioCapture
from src.voice.speech_decoder import (
    FinalRecognition,
    VoskSpeechDecoder,
)

logger = logging.getLogger(__name__)

# Guard-rails for user-supplied silence_threshold_ms.
_MIN_SILENCE_THRESHOLD_MS = 50
_MAX_SILENCE_THRESHOLD_MS = 500

# Guard-rails for user-supplied silence_rms_threshold.
_MIN_SILENCE_RMS_THRESHOLD = 100
_MAX_SILENCE_RMS_THRESHOLD = 5000
_DEFAULT_SILENCE_RMS_THRESHOLD = 500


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
        silence_threshold_ms: int = 250,
        silence_rms_threshold: int = _DEFAULT_SILENCE_RMS_THRESHOLD,
        vocabulary: list[str] | None = None,
    ) -> None:
        self._on_final = on_final
        self._on_runtime_error = on_runtime_error
        self._capture = MicrophoneAudioCapture(sample_rate=sample_rate)
        self._decoder = VoskSpeechDecoder(
            model_path=model_path, sample_rate=sample_rate, vocabulary=vocabulary
        )
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._silence_threshold_s = (
            max(
                _MIN_SILENCE_THRESHOLD_MS,
                min(int(silence_threshold_ms), _MAX_SILENCE_THRESHOLD_MS),
            )
            / 1000.0
        )
        self._silence_rms_threshold = max(
            _MIN_SILENCE_RMS_THRESHOLD,
            min(int(silence_rms_threshold), _MAX_SILENCE_RMS_THRESHOLD),
        )
        self._keywords: frozenset[str] = (
            frozenset(vocabulary) if vocabulary else frozenset()
        )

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
        logger.info(
            "voice_recognizer_start status=ok silence_threshold_s=%.3f silence_rms_threshold=%d",
            self._silence_threshold_s,
            self._silence_rms_threshold,
        )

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
        silence_onset: float | None = None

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

                # --- Natural finalization (existing Vosk end-of-speech) ---
                result = self._decoder.accept_audio(payload, timestamp)
                if result is not None:
                    silence_onset = None
                    self._on_final(result)
                    continue

                # --- Partial keyword match: fire immediately, no silence wait ---
                if (
                    self._keywords
                    and self._decoder.has_pending_speech
                    and self._decoder.last_partial_text in self._keywords
                ):
                    logger.debug(
                        "voice_partial_keyword_match partial=%r",
                        self._decoder.last_partial_text,
                    )
                    result = self._decoder.force_finalize(timestamp)
                    silence_onset = None
                    if result is not None:
                        self._on_final(result)
                    continue

                # --- Silence-based forced finalization ---
                if not self._decoder.has_pending_speech:
                    silence_onset = None
                    continue

                rms = _compute_rms(payload)
                if rms > self._silence_rms_threshold:
                    # Still speaking — reset silence tracking.
                    silence_onset = None
                    continue

                now = time.monotonic()
                if silence_onset is None:
                    silence_onset = now
                    logger.debug("voice_silence_onset ts=%.6f", now)
                    continue

                elapsed = now - silence_onset
                if elapsed >= self._silence_threshold_s:
                    logger.info(
                        "voice_force_finalize silence_duration=%.3fs threshold=%.3fs",
                        elapsed,
                        self._silence_threshold_s,
                    )
                    result = self._decoder.force_finalize(timestamp)
                    silence_onset = None
                    if result is not None:
                        self._on_final(result)

        except Exception as exc:
            if not self._stop_event.is_set():
                self._on_runtime_error(exc)


def _compute_rms(payload: bytes) -> float:
    """Compute RMS energy of 16-bit PCM audio data."""
    n_samples = len(payload) // 2
    if n_samples == 0:
        return 0.0
    samples = struct.unpack(f"<{n_samples}h", payload)
    sum_sq = sum(s * s for s in samples)
    return math.sqrt(sum_sq / n_samples)
