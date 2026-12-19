from pathlib import Path
from types import SimpleNamespace

import pytest

from ai_engine.speech import VoiceInputError, transcribe_audio


class FakeSpeechModel:
    def transcribe(self, audio: str, **kwargs: object) -> tuple[list[object], None]:
        assert Path(audio).read_bytes() == b"test-audio"
        assert kwargs["vad_filter"] is True
        return [
            SimpleNamespace(text=" Please"),
            SimpleNamespace(text=" restart Outlook. "),
        ], None


def test_transcribes_audio_locally() -> None:
    transcript = transcribe_audio(b"test-audio", model=FakeSpeechModel())

    assert transcript == "Please restart Outlook."


def test_rejects_empty_audio() -> None:
    with pytest.raises(VoiceInputError, match="Record a voice message"):
        transcribe_audio(b"", model=FakeSpeechModel())


def test_reports_when_recording_contains_no_speech() -> None:
    class SilentModel:
        def transcribe(self, audio: str, **kwargs: object) -> tuple[list[object], None]:
            return [], None

    with pytest.raises(VoiceInputError, match="No speech was detected"):
        transcribe_audio(b"test-audio", model=SilentModel())
