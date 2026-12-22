from pathlib import PurePath
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.auth import Principal, current_user, require_role
from app.database import get_session
from app.models import Course, Material, MaterialChunk, Question, QuizGeneration, Role
from app.services.course_access import can_read_course
from app.services.course_materials import persist_course_material
from app.services.material_documents import MAX_MATERIAL_BYTES, InvalidMaterial
from app.services.material_list_cache import invalidate_material_list, list_cached_materials
from app.services.supabase_storage import delete_object, download_object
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
    return list_cached_materials(course_id, session)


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
    content = file.file.read(MAX_MATERIAL_BYTES + 1)
    file.file.close()
    try:
        material, _ = persist_course_material(
            course_id=course_id,
            filename=filename,
            content=content,
            token=bearer_token(request),
            session=session,
        )
    except InvalidMaterial as exc:
        raise HTTPException(422, str(exc)) from exc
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
    invalidate_material_list(course.id)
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
    suffix = PurePath(material.original_filename).suffix.lower()
    mime_type = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain; charset=utf-8",
    }.get(suffix, "application/octet-stream")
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
    storage_key = material.storage_key
    course_id = material.course_id
    try:
        session.exec(delete(MaterialChunk).where(MaterialChunk.material_id == material_id))
        session.exec(delete(QuizGeneration).where(QuizGeneration.material_id == material_id))
        session.delete(material)
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23503":
            raise HTTPException(409, "This material is still referenced and cannot be removed.") from exc
        raise
    delete_object(storage_key, token)
    session.commit()
    invalidate_material_list(course_id)
