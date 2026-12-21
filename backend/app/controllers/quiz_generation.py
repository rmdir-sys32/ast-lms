from uuid import UUID

from fastapi import HTTPException
from sqlmodel import Session, select

from app.auth import Principal
from app.config import settings
from app.models import Course, Material, MaterialChunk, Question, Quiz
from app.schemas.quiz import GeneratedQuizResponse
from app.services.extractor import DocumentChunk, DocumentExtractionError, extract_document
from app.services.course_materials import persist_course_material
from app.services.material_documents import InvalidMaterial
from app.services.quiz_generator import QuizGenerationError, QuizModelPolicyError, generate_quiz
from app.services.quiz_rules import normalize_evidence


async def generate_quiz_from_document(
    course_id: UUID,
    filename: str,
    content: bytes,
    token: str,
    user: Principal,
    session: Session,
    num_questions: int,
    difficulty: str,
    model: str | None,
    material_id: UUID | None = None,
) -> GeneratedQuizResponse:
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")

    if not settings.openrouter_api_key:
        raise HTTPException(503, "OPENROUTER_API_KEY is not configured.")
    if material_id is not None:
        material = session.get(Material, material_id)
        if not material or material.course_id != course_id:
            raise HTTPException(404, "material not found")
    else:
        try:
            chunks = await extract_document(filename, content)
            material, _ = persist_course_material(
                course_id=course_id,
                filename=filename,
                content=content,
                token=token,
                session=session,
                allow_txt=True,
                extracted_chunks=chunks,
            )
        except (DocumentExtractionError, InvalidMaterial) as exc:
            raise HTTPException(400, str(exc)) from exc
    material_id = material.id
    stored_chunks = session.exec(select(MaterialChunk).where(
        MaterialChunk.material_id == material_id
    ).order_by(MaterialChunk.ordinal)).all()
    if not stored_chunks:
        raise HTTPException(400, "This material has no extracted text.")
    chunks = [DocumentChunk(text=row.text, location=row.location) for row in stored_chunks]
    sources = [(row.id, normalize_evidence(row.text)) for row in stored_chunks]
    session.rollback()  # Release the read transaction before the provider request.
    try:
        result = await generate_quiz(chunks, num_questions, difficulty, model)
    except QuizModelPolicyError as exc:
        raise HTTPException(422, str(exc)) from exc
    except QuizGenerationError as exc:
        raise HTTPException(502, str(exc)) from exc

    quiz = Quiz(course_id=course_id, title=result.topic[:160], duration_seconds=60 * num_questions)
    questions = []
    for candidate in result.questions:
        excerpt = normalize_evidence(candidate.source_excerpt)
        source_id = next((chunk_id for chunk_id, text in sources if excerpt in text), None)
        if source_id is None:
            raise HTTPException(502, "A generated question could not be matched to source evidence.")
        questions.append(Question(
            quiz_id=quiz.id,
            prompt=candidate.question,
            options=[{"id": str(index), "text": option} for index, option in enumerate(candidate.options)],
            correct_option_id=str(candidate.correct_option_index),
            source_chunk_id=source_id,
            source_excerpt=candidate.source_excerpt,
        ))
    quiz_id = quiz.id
    session.add(quiz)
    session.flush()
    session.add_all(questions)
    session.commit()
    return GeneratedQuizResponse(**result.model_dump(), quiz_id=quiz_id, material_id=material_id)
