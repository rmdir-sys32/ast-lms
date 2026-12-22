from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from sqlmodel import Session

from app.auth import Principal, require_role
from app.config import settings
from app.controllers.quiz_generation import generate_quiz_from_document
from app.database import get_session
from app.models import Role
from app.schemas.quiz import GeneratedQuizResponse


router = APIRouter(prefix="/api/v1/quizzes", tags=["AI quiz generation"])


@router.post("/generate", response_model=GeneratedQuizResponse)
async def generate_quiz_endpoint(
    request: Request,
    course_id: UUID = Form(...),
    file: UploadFile | None = File(default=None),
    material_id: UUID | None = Form(default=None),
    num_questions: int = Form(default=5, ge=1, le=20),
    difficulty: Literal["easy", "medium", "hard"] = Form(default="medium"),
    model: str | None = Form(default=None, max_length=200),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", min_length=8, max_length=128),
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    if (file is None) == (material_id is None):
        raise HTTPException(422, "Provide exactly one of file or material_id.")
    filename = ""
    content = b""
    if file is not None:
        filename = file.filename or ""
        suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if suffix not in {"pdf", "docx", "txt"}:
            raise HTTPException(400, "Only PDF, DOCX, and TXT files are supported.")
        content = await file.read(settings.max_upload_bytes + 1)
        await file.close()
        if not content:
            raise HTTPException(400, "The uploaded file is empty.")
        if len(content) > settings.max_upload_bytes:
            raise HTTPException(413, "The file exceeds the configured upload limit.")
    return await generate_quiz_from_document(
        course_id=course_id,
        filename=filename,
        content=content,
        token=request.headers.get("authorization", "").partition(" ")[2],
        user=user,
        session=session,
        num_questions=num_questions,
        difficulty=difficulty,
        model=model,
        material_id=material_id,
        request_key=idempotency_key.strip() if idempotency_key else None,
    )
