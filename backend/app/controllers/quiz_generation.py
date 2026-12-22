import hashlib
import json
from datetime import timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.auth import Principal
from app.config import is_free_quiz_model, settings
from app.models import Course, Material, MaterialChunk, Question, Quiz, QuizGeneration, utc_now
from app.schemas.quiz import GeneratedQuizResponse
from app.services.extractor import DocumentChunk, DocumentExtractionError, extract_document
from app.services.course_materials import persist_course_material
from app.services.material_documents import InvalidMaterial
from app.services.quiz_generator import (
    QuizCompletion,
    QuizGenerationError,
    QuizModelPolicyError,
    generate_quiz,
    validate_quiz_content,
)
from app.services.quiz_rules import normalize_evidence


def request_fingerprint(
    *,
    user_id: UUID,
    course_id: UUID,
    source_hash: str,
    num_questions: int,
    difficulty: str,
    model: str,
) -> str:
    payload = {
        "user_id": str(user_id),
        "course_id": str(course_id),
        "source_hash": source_hash,
        "num_questions": num_questions,
        "difficulty": difficulty,
        "model": model,
        "fallbacks": settings.fallback_model_list,
        "prompt_version": 1,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def load_stored_chunks(material_id: UUID, session: Session):
    rows = session.exec(
        select(MaterialChunk)
        .where(MaterialChunk.material_id == material_id)
        .order_by(MaterialChunk.ordinal)
    ).all()
    if not rows:
        raise HTTPException(400, "This material has no extracted text.")
    chunks = [DocumentChunk(text=row.text, location=row.location) for row in rows]
    return rows, chunks


def load_material_chunks(material_id: UUID, course_id: UUID, session: Session):
    material = session.get(Material, material_id)
    if not material or material.course_id != course_id:
        raise HTTPException(404, "material not found")
    return load_stored_chunks(material_id, session)


def find_generation(user_id: UUID, request_key: str | None, session: Session):
    if not request_key:
        return None
    return session.exec(
        select(QuizGeneration).where(
            QuizGeneration.user_id == user_id,
            QuizGeneration.request_key == request_key,
        )
    ).first()


def create_generation(
    *,
    user: Principal,
    course_id: UUID,
    material_id: UUID | None,
    request_key: str | None,
    fingerprint: str,
    model: str,
    session: Session,
) -> QuizGeneration:
    row = QuizGeneration(
        user_id=user.id,
        course_id=course_id,
        material_id=material_id,
        request_key=request_key,
        request_fingerprint=fingerprint,
        provider_model=model,
        status="pending",
    )
    session.add(row)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if request_key and find_generation(user.id, request_key, session):
            raise HTTPException(409, "This quiz generation request is already in progress.") from exc
        raise
    session.refresh(row)
    return row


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
    request_key: str | None = None,
) -> GeneratedQuizResponse:
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    if not settings.openrouter_api_key:
        raise HTTPException(503, "OPENROUTER_API_KEY is not configured.")

    selected_model = (model or settings.default_quiz_model).strip()
    if not is_free_quiz_model(selected_model):
        raise HTTPException(422, "Only OpenRouter free models are allowed for quiz generation.")

    stored_chunks = []
    chunks = []
    if material_id is not None:
        stored_chunks, chunks = load_material_chunks(material_id, course_id, session)
        source_hash = hashlib.sha256(
            "\n".join(row.text for row in stored_chunks).encode()
        ).hexdigest()
    else:
        source_hash = hashlib.sha256(filename.casefold().encode() + b"\0" + content).hexdigest()

    fingerprint = request_fingerprint(
        user_id=user.id,
        course_id=course_id,
        source_hash=source_hash,
        num_questions=num_questions,
        difficulty=difficulty,
        model=selected_model,
    )
    generation = find_generation(user.id, request_key, session)
    if generation:
        if generation.request_fingerprint != fingerprint:
            raise HTTPException(409, "Idempotency-Key was already used for a different quiz request.")
        if generation.status == "complete" and generation.response_payload:
            return GeneratedQuizResponse.model_validate_json(generation.response_payload)
        if generation.status == "invalid":
            raise HTTPException(502, generation.error_detail or "The cached OpenRouter response was invalid.")
        if generation.status == "pending":
            if generation.created_at > utc_now() - timedelta(minutes=2):
                raise HTTPException(409, "This quiz generation request is still in progress.")
            generation.status = "failed"
        if generation.material_id is not None:
            material_id = generation.material_id
            stored_chunks, chunks = load_material_chunks(material_id, course_id, session)
        generation.status = "pending"
        generation.created_at = utc_now()
        generation.error_detail = None
        session.add(generation)
        session.commit()
    else:
        generation = create_generation(
            user=user,
            course_id=course_id,
            material_id=material_id,
            request_key=request_key,
            fingerprint=fingerprint,
            model=selected_model,
            session=session,
        )

    if material_id is None:
        try:
            extracted = await extract_document(filename, content)
            material, _ = persist_course_material(
                course_id=course_id,
                filename=filename,
                content=content,
                token=token,
                session=session,
                allow_txt=True,
                extracted_chunks=extracted,
            )
        except (DocumentExtractionError, InvalidMaterial) as exc:
            generation.status = "failed"
            generation.error_detail = str(exc)
            session.add(generation)
            session.commit()
            raise HTTPException(400, str(exc)) from exc
        material_id = material.id
        generation.material_id = material_id
        session.add(generation)
        session.commit()
        stored_chunks, chunks = load_stored_chunks(material_id, session)

    sources = [(row.id, normalize_evidence(row.text)) for row in stored_chunks]
    session.rollback()

    def persist_provider_response(reply: QuizCompletion) -> None:
        generation.raw_content = reply.content
        generation.provider_model = reply.model
        generation.finish_reason = reply.finish_reason
        generation.prompt_tokens = reply.prompt_tokens
        generation.completion_tokens = reply.completion_tokens
        generation.status = "received"
        session.add(generation)
        session.commit()

    try:
        if generation.status == "received":
            completion = QuizCompletion(
                model=generation.provider_model,
                content=generation.raw_content,
                finish_reason=generation.finish_reason,
                prompt_tokens=generation.prompt_tokens,
                completion_tokens=generation.completion_tokens,
            )
            result = validate_quiz_content(completion, num_questions, difficulty)
        else:
            result = await generate_quiz(
                chunks,
                num_questions,
                difficulty,
                model,
                on_response=persist_provider_response,
            )
    except QuizModelPolicyError as exc:
        generation.status = "failed"
        generation.error_detail = str(exc)
        session.add(generation)
        session.commit()
        raise HTTPException(422, str(exc)) from exc
    except QuizGenerationError as exc:
        generation.status = "invalid" if generation.status == "received" else "failed"
        generation.error_detail = str(exc)
        session.add(generation)
        session.commit()
        raise HTTPException(502, str(exc)) from exc

    quiz = Quiz(course_id=course_id, title=result.topic[:160], duration_seconds=60 * num_questions)
    questions = []
    for candidate in result.questions:
        excerpt = normalize_evidence(candidate.source_excerpt)
        source_id = next((chunk_id for chunk_id, text in sources if excerpt in text), None)
        if source_id is None:
            # Allow verbatim excerpts that cross a chunk boundary.
            source_id = next(
                (
                    chunk_id
                    for (chunk_id, text), (_, next_text) in zip(sources, sources[1:])
                    if excerpt in f"{text} {next_text}"
                ),
                None,
            )
        if source_id is None:
            generation.status = "invalid"
            generation.error_detail = "A generated question could not be matched to source evidence."
            session.add(generation)
            session.commit()
            raise HTTPException(502, generation.error_detail)
        questions.append(Question(
            quiz_id=quiz.id,
            prompt=candidate.question,
            options=[{"id": str(index), "text": option} for index, option in enumerate(candidate.options)],
            correct_option_id=str(candidate.correct_option_index),
            source_chunk_id=source_id,
            source_excerpt=candidate.source_excerpt,
        ))
    session.add(quiz)
    session.flush()
    session.add_all(questions)
    response = GeneratedQuizResponse(**result.model_dump(), quiz_id=quiz.id, material_id=material_id)
    generation.quiz_id = quiz.id
    generation.status = "complete"
    generation.response_payload = response.model_dump_json()
    generation.error_detail = None
    session.add(generation)
    session.commit()
    return response
