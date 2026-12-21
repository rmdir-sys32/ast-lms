import asyncio
from dataclasses import dataclass
from io import BytesIO
from zipfile import BadZipFile

import pymupdf
from docx import Document

from app.config import settings


@dataclass(frozen=True)
class DocumentChunk:
    text: str
    location: str


class DocumentExtractionError(ValueError):
    pass


def normalize_text(text: str) -> str:
    return " ".join(text.split())


def split_text(text: str, limit: int) -> list[str]:
    if limit < 1:
        raise ValueError("Chunk character limit must be positive.")
    remaining = normalize_text(text)
    chunks = []
    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break
        end = remaining.rfind(" ", 0, limit + 1)
        if end < max(1, limit // 2):
            end = limit
        chunks.append(remaining[:end].strip())
        remaining = remaining[end:].strip()
    return [chunk for chunk in chunks if chunk]


def extract_document_sync(
    filename: str,
    content: bytes,
    max_chars: int | None = None,
) -> list[DocumentChunk]:
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    char_limit = settings.document_chunk_chars if max_chars is None else max_chars
    if suffix not in {"pdf", "docx", "txt"}:
        raise DocumentExtractionError("Only PDF, DOCX, and TXT files are supported.")
    if not content:
        raise DocumentExtractionError("The uploaded file is empty.")

    try:
        if suffix == "pdf":
            with pymupdf.open(stream=content, filetype="pdf") as document:
                blocks = [(f"Page {page_number}", page.get_text("text")) for page_number, page in enumerate(document, 1)]
        elif suffix == "docx":
            document = Document(BytesIO(content))
            blocks = [(f"Paragraph {index}", paragraph.text) for index, paragraph in enumerate(document.paragraphs, 1)]
            blocks.extend(
                (f"Table {table_index}, row {row_index}", " ".join(cell.text for cell in row.cells))
                for table_index, table in enumerate(document.tables, 1)
                for row_index, row in enumerate(table.rows, 1)
            )
        else:
            blocks = [(f"Line {index}", line) for index, line in enumerate(content.decode("utf-8-sig").splitlines(), 1)]
    except (UnicodeDecodeError, BadZipFile, ValueError, OSError) as exc:
        raise DocumentExtractionError("The file could not be read as a valid PDF, DOCX, or UTF-8 TXT document.") from exc
    except Exception as exc:
        raise DocumentExtractionError("The file could not be extracted.") from exc

    chunks = [
        DocumentChunk(text=chunk, location=location)
        for location, text in blocks
        for chunk in split_text(text, char_limit)
    ]
    if not chunks:
        raise DocumentExtractionError("No readable text was found in this file.")
    return chunks


async def extract_document(
    filename: str,
    content: bytes,
    max_chars: int | None = None,
) -> list[DocumentChunk]:
    return await asyncio.to_thread(extract_document_sync, filename, content, max_chars)
