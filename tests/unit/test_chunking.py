import pytest

from ai_engine.ingestion.chunking import chunk_text


def test_chunk_text_respects_size_and_overlap() -> None:
    text = " ".join(f"word{index}" for index in range(80))

    chunks = chunk_text(text, max_characters=80, overlap=12)

    assert len(chunks) > 1
    assert all(0 < len(chunk) <= 80 for chunk in chunks)
    assert all(
        chunks[index][-12:] in chunks[index + 1]
        for index in range(len(chunks) - 1)
    )


def test_chunk_text_ignores_blank_content() -> None:
    assert chunk_text(" \n \t ") == []


@pytest.mark.parametrize(
    ("max_characters", "overlap"),
    [(0, 0), (10, -1), (10, 10), (10, 11)],
)
def test_chunk_text_rejects_invalid_sizes(
    max_characters: int, overlap: int
) -> None:
    with pytest.raises(ValueError):
        chunk_text("content", max_characters, overlap)
