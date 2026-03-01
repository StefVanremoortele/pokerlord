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

    def __init__(
        self,
        model_path: str,
        sample_rate: int = 16000,
        vocabulary: list[str] | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self._has_partial = False
        self._last_partial_text = ""
        try:
            self._model = Model(model_path)
            if vocabulary:
                # Constrain recognition to the provided words.
                # [unk] catches everything else so Vosk does not force-fit
                # random noise onto a valid keyword.
                vocab = list(vocabulary)
                if "[unk]" not in vocab:
                    vocab.append("[unk]")
                grammar_json = json.dumps(vocab)
                self._recognizer = KaldiRecognizer(
                    self._model, float(sample_rate), grammar_json
                )
                logger.info("voice_decoder_init vocabulary=%s", grammar_json)
            else:
                self._recognizer = KaldiRecognizer(self._model, float(sample_rate))
                logger.info("voice_decoder_init vocabulary=unconstrained")
        except Exception as exc:
            raise SpeechDecoderError(
                f"Failed to load Vosk model from {model_path}."
            ) from exc

    @property
    def has_pending_speech(self) -> bool:
        """Return True when the recognizer has partially recognized speech."""
        return self._has_partial

    @property
    def last_partial_text(self) -> str:
        """Return the most recent partial recognition text."""
        return self._last_partial_text

    def accept_audio(self, payload: bytes, timestamp: float) -> FinalRecognition | None:
        """Process an audio frame and return finalized recognition text, if any."""
        try:
            is_final = self._recognizer.AcceptWaveform(payload)
        except Exception as exc:
            logger.warning("voice_decode_error=%s", exc)
            return None

        if is_final:
            self._has_partial = False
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

        # Track partial recognition state for silence-based finalization.
        try:
            partial_raw = self._recognizer.PartialResult()
            partial_parsed = json.loads(partial_raw)
            partial_text = str(partial_parsed.get("partial", "")).strip()
            was_pending = self._has_partial
            self._has_partial = bool(partial_text)
            self._last_partial_text = partial_text
            if self._has_partial and not was_pending:
                logger.debug("voice_speech_detected partial=%r", partial_text)
        except Exception:
            pass

        return None

    def force_finalize(self, timestamp: float) -> FinalRecognition | None:
        """Force-finalize pending speech and reset recognizer state."""
        self._has_partial = False
        try:
            raw = self._recognizer.FinalResult()
        except Exception as exc:
            logger.warning("voice_force_finalize_error=%s", exc)
            return None

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("voice_decode_invalid_json=%r", raw)
            return None

        text = str(parsed.get("text", "")).strip()
        if not text:
            return None

        logger.info("voice_force_finalized text=%r", text)
        signature = json.dumps(parsed, sort_keys=True, separators=(",", ":"))
        return FinalRecognition(text=text, timestamp=timestamp, signature=signature)
