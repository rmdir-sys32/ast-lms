from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import models  # register SQLModel tables before startup
from app.auth import AuthenticationMiddleware, Principal, current_user, require_role
from app.config import settings
from app.database import create_tables
from app.models import Role
from app.controllers.courses import router as courses_router
from app.controllers.materials import router as materials_router
from app.controllers.quizzes import router as quizzes_router
from app.controllers.attempts import router as attempts_router
from app.routers.quiz import router as ai_quiz_router

app = FastAPI(title="AST LMS API", version="0.1.0")
app.add_middleware(AuthenticationMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(courses_router)
app.include_router(materials_router)
app.include_router(quizzes_router)
app.include_router(attempts_router)
app.include_router(ai_quiz_router)


@app.on_event("startup")
def initialize_database() -> None:
    create_tables()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/me")
def me(user: Principal = Depends(current_user)) -> dict[str, str]:
    return {"id": str(user.id), "role": user.role.value, "display_name": user.display_name}


@app.get("/api/instructor/dashboard")
def instructor_dashboard(
    user: Principal = Depends(require_role(Role.instructor)),
) -> dict[str, str]:
    return {"message": f"Welcome, {user.display_name}", "role": user.role.value}


@app.get("/api/student/dashboard")
def student_dashboard(
    user: Principal = Depends(require_role(Role.student)),
) -> dict[str, str]:
    return {"message": f"Welcome, {user.display_name}", "role": user.role.value}
