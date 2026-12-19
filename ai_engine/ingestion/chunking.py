from __future__ import annotations

import re


def chunk_text(text: str, max_characters: int = 1200, overlap: int = 150) -> list[str]:
    if max_characters < 1 or overlap < 0 or overlap >= max_characters:
        raise ValueError("Require max_characters > overlap >= 0.")

    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + max_characters, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(normalized):
            break
        start = max(end - overlap, start + 1)

    return chunks
