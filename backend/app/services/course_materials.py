from uuid import UUID, uuid4
from app.services.material_list_cache import invalidate_material_list

from fastapi import HTTPException
from sqlmodel import Session

from app.models import ExtractionState, Material, MaterialChunk
from app.services.extractor import DocumentChunk, DocumentExtractionError, extract_document_sync
from app.services.material_documents import InvalidMaterial, validate_upload
from app.services.supabase_storage import delete_object, upload_object


def persist_course_material(
    course_id: UUID,
    filename: str,
    content: bytes,
    token: str,
    session: Session,
    *,
    allow_txt: bool = False,
    extracted_chunks: list[DocumentChunk] | None = None,
) -> tuple[Material, list[DocumentChunk]]:
    filename = filename.strip()
    if not filename or len(filename) > 255:
        raise InvalidMaterial("Filename must be between 1 and 255 characters.")
    suffix, mime_type = validate_upload(filename, content, allow_txt=allow_txt)

    extraction_error = None
    if extracted_chunks is None:
        try:
            extracted_chunks = extract_document_sync(filename, content)
        except DocumentExtractionError as exc:
            extracted_chunks = []
            extraction_error = str(exc)

    storage_key = f"{course_id}/{uuid4()}.{suffix}"
    upload_object(storage_key, token, content, mime_type)
    material = Material(
        course_id=course_id,
        original_filename=filename,
        storage_key=storage_key,
        extraction_status=ExtractionState.ready if extracted_chunks else ExtractionState.failed,
        extraction_error=extraction_error,
    )
    session.add(material)
    for ordinal, chunk in enumerate(extracted_chunks):
        session.add(
            MaterialChunk(
                material_id=material.id,
                ordinal=ordinal,
                text=chunk.text,
                location=chunk.location,
            )
        )
    try:
        session.commit()
    except Exception:
        session.rollback()
        try:
            delete_object(storage_key, token)
        except HTTPException:
            pass
        raise
    invalidate_material_list(course_id)
    session.refresh(material)
    return material, extracted_chunks
