from app.config import settings
from app.services.extractor import DocumentExtractionError, extract_document_sync


MAX_MATERIAL_BYTES = settings.max_upload_bytes
PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class InvalidMaterial(ValueError):
    pass


def validate_upload(filename: str, content: bytes, allow_txt: bool = False) -> tuple[str, str]:
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    supported = {"pdf", "docx", "txt"} if allow_txt else {"pdf", "docx"}
    if suffix not in supported:
        supported_text = "PDF, DOCX, and TXT" if allow_txt else "PDF and DOCX"
        raise InvalidMaterial(f"Only {supported_text} files are supported.")
    if not content:
        raise InvalidMaterial("The uploaded file is empty.")
    if len(content) > MAX_MATERIAL_BYTES:
        raise InvalidMaterial("The file exceeds the 15 MB upload limit.")

    if suffix == "pdf":
        if not content.startswith(b"%PDF-"):
            raise InvalidMaterial("The file does not have a valid PDF signature.")
        return suffix, PDF_MIME
    if suffix == "docx":
        if not content.startswith(b"PK\x03\x04"):
            raise InvalidMaterial("The file does not have a valid DOCX signature.")
        return suffix, DOCX_MIME
    try:
        content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidMaterial("TXT files must use UTF-8 encoding.") from exc
    return suffix, "text/plain"


def extract_chunks(suffix: str, content: bytes) -> list[tuple[str, str]]:
    try:
        return [(chunk.location, chunk.text) for chunk in extract_document_sync(f"material.{suffix}", content)]
    except DocumentExtractionError as exc:
        raise InvalidMaterial(str(exc)) from exc
