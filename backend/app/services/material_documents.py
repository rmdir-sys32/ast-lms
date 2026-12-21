from io import BytesIO
from zipfile import BadZipFile

from docx import Document
from pypdf import PdfReader


MAX_MATERIAL_BYTES = 15 * 1024 * 1024
PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class InvalidMaterial(ValueError):
    pass


def validate_upload(filename: str, content: bytes) -> tuple[str, str]:
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in {"pdf", "docx"}:
        raise InvalidMaterial("Only PDF and DOCX files are supported.")
    if not content:
        raise InvalidMaterial("The uploaded file is empty.")
    if len(content) > MAX_MATERIAL_BYTES:
        raise InvalidMaterial("The file exceeds the 15 MB upload limit.")

    if suffix == "pdf":
        if not content.startswith(b"%PDF-"):
            raise InvalidMaterial("The file does not have a valid PDF signature.")
        return suffix, PDF_MIME
    if not content.startswith(b"PK\x03\x04"):
        raise InvalidMaterial("The file does not have a valid DOCX signature.")
    return suffix, DOCX_MIME


def extract_chunks(suffix: str, content: bytes) -> list[tuple[str, str]]:
    try:
        if suffix == "pdf":
            pages = [(f"Page {index}", page.extract_text() or "") for index, page in enumerate(PdfReader(BytesIO(content)).pages, 1)]
        else:
            document = Document(BytesIO(content))
            pages = [(f"Paragraph {index}", paragraph.text) for index, paragraph in enumerate(document.paragraphs, 1)]
            pages.extend(
                (f"Table {table_index}, row {row_index}", " ".join(cell.text for cell in row.cells))
                for table_index, table in enumerate(document.tables, 1)
                for row_index, row in enumerate(table.rows, 1)
            )
    except (ValueError, BadZipFile, OSError) as exc:
        raise InvalidMaterial("The file could not be read. Re-export it as a valid PDF or DOCX and try again.") from exc
    except Exception as exc:
        raise InvalidMaterial("The file could not be extracted. Re-export it as a valid PDF or DOCX and try again.") from exc

    chunks: list[tuple[str, str]] = []
    for location, text in pages:
        text = " ".join(text.split())
        for start in range(0, len(text), 1200):
            chunk = text[start:start + 1200].strip()
            if chunk:
                chunks.append((location, chunk))
    if not chunks:
        raise InvalidMaterial("No readable text was found in this file.")
    return chunks
