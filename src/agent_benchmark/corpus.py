from __future__ import annotations

import re
from pathlib import Path

from .schemas import SourceDocument

_ID = re.compile(r"Document ID:\s*([A-Z]+-\d+)")


def load_corpus(directory: Path) -> list[SourceDocument]:
    docs: list[SourceDocument] = []
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = _ID.search(text)
        if not match:
            raise ValueError(f"Missing Document ID in {path}")
        docs.append(SourceDocument(document_id=match.group(1), title=path.stem, text=text))
    if not docs:
        raise ValueError(f"No markdown source documents found in {directory}")
    return docs


def passages(document: SourceDocument) -> list[tuple[str, str]]:
    result = []
    for line in document.text.splitlines():
        match = re.match(r"Document ID:.*?Section (\d+):\s*(.*)", line)
        if match:
            # The bundled source has sections on a single line; split these while retaining anchors.
            chunks = re.split(r" Section (\d+):\s*", line.split("Document ID:", 1)[-1])
            for i in range(1, len(chunks), 2):
                content = chunks[i + 1].strip()
                sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", content)
                result.extend(
                    (f"Section {chunks[i]}", sentence.strip())
                    for sentence in sentences
                    if sentence.strip()
                )
    return result
