from pathlib import PurePath
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlmodel import Session, select

from app.auth import Principal, current_user, require_role
from app.database import get_session
from app.models import Course, Material, MaterialChunk, Question, Role, ExtractionState
from app.services.course_access import can_read_course
from app.services.material_documents import MAX_MATERIAL_BYTES, InvalidMaterial, extract_chunks, validate_upload
from app.services.supabase_storage import delete_object, download_object, upload_object
from app.views.course import MaterialUpdate, MaterialView


router = APIRouter(tags=["materials"])


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Bearer token required")
    return token


@router.get("/api/courses/{course_id}/materials", response_model=list[MaterialView])
def list_materials(
    course_id: UUID,
    user: Principal = Depends(current_user),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course or not can_read_course(course, user, session):
        raise HTTPException(404, "course not found")
    return session.exec(select(Material).where(Material.course_id == course_id).order_by(Material.created_at)).all()


@router.post(
    "/api/courses/{course_id}/materials",
    status_code=201,
    response_model=MaterialView,
)
def upload_material(
    course_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")

    filename = PurePath(file.filename or "").name.strip()
    if not filename:
        raise HTTPException(422, "a filename is required")
    if len(filename) > 255:
        raise HTTPException(422, "Filename must not exceed 255 characters.")
    content = file.file.read(MAX_MATERIAL_BYTES + 1)
    try:
        suffix, mime_type = validate_upload(filename, content)
    except InvalidMaterial as exc:
        raise HTTPException(422, str(exc)) from exc

    try:
        chunks = extract_chunks(suffix, content)
        extraction_status = ExtractionState.ready
        extraction_error = None
    except InvalidMaterial as exc:
        chunks = []
        extraction_status = ExtractionState.failed
        extraction_error = str(exc)

    storage_key = f"{course_id}/{uuid4()}.{suffix}"
    token = bearer_token(request)
    upload_object(storage_key, token, content, mime_type)
    material = Material(
        course_id=course_id,
        original_filename=filename,
        storage_key=storage_key,
        extraction_status=extraction_status,
        extraction_error=extraction_error,
    )
    session.add(material)
    for ordinal, (location, text) in enumerate(chunks):
        session.add(MaterialChunk(material_id=material.id, ordinal=ordinal, text=text, location=location))
    try:
        session.commit()
        session.refresh(material)
    except Exception:
        session.rollback()
        try:
            delete_object(storage_key, token)
        except HTTPException:
            pass
        raise

    return material


@router.patch("/api/materials/{material_id}", response_model=MaterialView)
def rename_material(
    material_id: UUID,
    payload: MaterialUpdate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    material = session.get(Material, material_id)
    if not material:
        raise HTTPException(404, "material not found")
    course = session.get(Course, material.course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "material not found")
    filename = PurePath(payload.original_filename).name.strip()
    old_extension = PurePath(material.original_filename).suffix.lower()
    if PurePath(filename).suffix.lower() != old_extension:
        raise HTTPException(422, "Keep the original PDF or DOCX file extension when renaming.")
    if not filename or len(filename) > 255:
        raise HTTPException(422, "Filename must be between 1 and 255 characters.")
    material.original_filename = filename
    session.add(material)
    session.commit()
    session.refresh(material)
    return material


@router.get("/api/materials/{material_id}/download")
def download_material(
    material_id: UUID,
    request: Request,
    user: Principal = Depends(current_user),
    session: Session = Depends(get_session),
):
    material = session.get(Material, material_id)
    if not material:
        raise HTTPException(404, "material not found")
    course = session.get(Course, material.course_id)
    if not course or not can_read_course(course, user, session):
        raise HTTPException(404, "material not found")
    token = bearer_token(request)
    content = download_object(material.storage_key, token)
    mime_type = "application/pdf" if material.original_filename.lower().endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return Response(
        content=content,
        media_type=mime_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(material.original_filename)}"},
    )


@router.delete("/api/materials/{material_id}", status_code=204)
def delete_material(
    material_id: UUID,
    request: Request,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    material = session.get(Material, material_id)
    if not material:
        raise HTTPException(404, "material not found")
    course = session.get(Course, material.course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "material not found")
    used = session.exec(
        select(Question.id)
        .join(MaterialChunk, Question.source_chunk_id == MaterialChunk.id)
        .where(MaterialChunk.material_id == material_id)
    ).first()
    if used:
        raise HTTPException(409, "This material supports a quiz question and cannot be removed.")
    token = bearer_token(request)
    delete_object(material.storage_key, token)
    for chunk in session.exec(select(MaterialChunk).where(MaterialChunk.material_id == material_id)).all():
        session.delete(chunk)
    session.delete(material)
    session.commit()
