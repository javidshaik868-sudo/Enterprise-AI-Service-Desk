from __future__ import annotations

import os
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Protocol


class VoiceInputError(RuntimeError):
    """Raised when speech cannot be transcribed locally."""


class SpeechModel(Protocol):
    def transcribe(self, audio: str, **kwargs: object) -> tuple[object, object]: ...


@lru_cache(maxsize=1)
def _load_speech_model() -> SpeechModel:
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise VoiceInputError(
            "Voice transcription is unavailable. Install the project requirements."
        ) from error

    model_name = os.environ.get("WHISPER_MODEL", "tiny")
    try:
        return WhisperModel(model_name, device="cpu", compute_type="int8")
    except (OSError, RuntimeError, ValueError) as error:
        raise VoiceInputError(
            f"Could not load the local speech model '{model_name}': {error}"
        ) from error


def transcribe_audio(audio_data: bytes, model: SpeechModel | None = None) -> str:
    if not audio_data:
        raise VoiceInputError("Record a voice message before transcribing it.")

    speech_model = model or _load_speech_model()
    language = os.environ.get("WHISPER_LANGUAGE")
    options: dict[str, object] = {"vad_filter": True}
    if language:
        options["language"] = language

    try:
        with tempfile.TemporaryDirectory(prefix="thara-voice-") as directory:
            audio_path = Path(directory) / "recording.wav"
            audio_path.write_bytes(audio_data)
            segments, _ = speech_model.transcribe(str(audio_path), **options)
            transcript = " ".join(segment.text.strip() for segment in segments).strip()
    except (OSError, RuntimeError, ValueError) as error:
        raise VoiceInputError(f"Could not transcribe the voice message: {error}") from error

    if not transcript:
        raise VoiceInputError("No speech was detected. Try recording your message again.")
    return transcript
