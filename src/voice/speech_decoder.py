"""Vosk speech-to-text."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass

from vosk import KaldiRecognizer, Model

logger = logging.getLogger(__name__)


class SpeechDecoderError(RuntimeError):
    """Raised when Vosk model loading or decoding setup fails."""


@dataclass(frozen=True)
class FinalRecognition:
    """Finalized recognition result from Vosk."""

    text: str
    timestamp: float
    signature: str


def resolve_model_path(model_path: str, app_root: str) -> str:
    """Resolve model path; relative paths are interpreted from app root."""
    if not model_path or not isinstance(model_path, str):
        raise SpeechDecoderError(
            "Voice model path is required when voice recognition is enabled."
        )

    candidate = (
        model_path if os.path.isabs(model_path) else os.path.join(app_root, model_path)
    )
    resolved = os.path.abspath(candidate)

    if not os.path.isdir(resolved):
        raise SpeechDecoderError(
            f"Configured Vosk model path does not exist: {resolved}"
        )

    return resolved


class VoskSpeechDecoder:
    """Decode PCM audio frames into finalized text with Vosk."""

    def __init__(self, model_path: str, sample_rate: int = 16000) -> None:
        self.sample_rate = sample_rate
        try:
            self._model = Model(model_path)
            self._recognizer = KaldiRecognizer(self._model, float(sample_rate))
        except Exception as exc:
            raise SpeechDecoderError(
                f"Failed to load Vosk model from {model_path}."
            ) from exc

    def accept_audio(self, payload: bytes, timestamp: float) -> FinalRecognition | None:
        """Process an audio frame and return finalized recognition text, if any."""
        try:
            is_final = self._recognizer.AcceptWaveform(payload)
        except Exception as exc:
            logger.warning("voice_decode_error=%s", exc)
            return None

        if not is_final:
            return None

        raw = self._recognizer.Result()
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("voice_decode_invalid_json=%r", raw)
            return None

        text = str(parsed.get("text", "")).strip()
        if not text:
            return None

        signature = json.dumps(parsed, sort_keys=True, separators=(",", ":"))
        return FinalRecognition(text=text, timestamp=timestamp, signature=signature)
