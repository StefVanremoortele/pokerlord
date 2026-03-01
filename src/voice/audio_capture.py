"""Microphone audio acquisition."""

from __future__ import annotations

import logging
import queue
import time

import sounddevice as sd

logger = logging.getLogger(__name__)


class AudioCaptureError(RuntimeError):
    """Raised when microphone capture cannot be started or maintained."""


class MicrophoneAudioCapture:
    """Capture raw PCM audio frames from the default microphone device."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "int16",
        blocksize: int = 4000,
    ) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype
        self.blocksize = blocksize
        self._queue: queue.Queue[tuple[bytes, float]] = queue.Queue(maxsize=64)
        self._stream: sd.RawInputStream | None = None

    def start(self) -> None:
        """Start microphone capture."""
        if self._stream is not None:
            return

        try:
            self._stream = sd.RawInputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype,
                blocksize=self.blocksize,
                callback=self._on_audio,
            )
            self._stream.start()
        except Exception as exc:
            self._stream = None
            raise AudioCaptureError(
                "Microphone initialization failed. Verify input device availability "
                "and OS microphone permission."
            ) from exc

    def stop(self) -> None:
        """Stop and close microphone capture."""
        stream = self._stream
        self._stream = None
        if stream is None:
            return
        try:
            stream.stop()
            stream.close()
        except Exception:
            logger.debug("Microphone stream stop raised.", exc_info=True)

        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def read(self, timeout: float = 0.25) -> tuple[bytes, float] | None:
        """Read one audio frame from the capture queue."""
        if self._stream is None:
            return None
        try:
            return self._queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def is_active(self) -> bool:
        """Return True when the capture stream is running."""
        return self._stream is not None and self._stream.active

    def _on_audio(self, indata, frames, timing, status) -> None:
        if status:
            logger.warning("voice_audio_status=%s", status)

        payload = bytes(indata)
        ts = time.monotonic()

        try:
            self._queue.put_nowait((payload, ts))
        except queue.Full:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait((payload, ts))
            except queue.Full:
                logger.debug("Dropping audio frame due to full queue.")
