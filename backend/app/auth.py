from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.concurrency import run_in_threadpool
from supabase import Client, create_client
from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.models import Role, UserProfile

_supabase: Client | None = None


@dataclass(frozen=True)
class Principal:
    id: UUID
    role: Role
    display_name: str


def get_supabase() -> Client:
    global _supabase
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Supabase Auth is not configured")
    if _supabase is None:
        _supabase = create_client(settings.supabase_url, settings.supabase_anon_key)
    return _supabase


def resolve_principal(token: str, session: Session) -> Principal:
    try:
        auth_user = get_supabase().auth.get_user(token).user
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc
    profile = session.get(UserProfile, UUID(auth_user.id))
    if profile is None:
        raise HTTPException(status_code=403, detail="No application role is assigned to this account")
    return Principal(
        id=profile.id,
        role=Role(profile.role),
        display_name=profile.display_name,
    )


class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or not request.url.path.startswith("/api/"):
            return await call_next(request)

        authorization = request.headers.get("authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return JSONResponse({"detail": "Bearer token required"}, status_code=401)

        try:
            if engine is None:
                return JSONResponse({"detail": "DATABASE_URL is not configured"}, status_code=503)
            request.state.principal = await run_in_threadpool(resolve_request_principal, token)
        except HTTPException as exc:
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        except Exception:
            return JSONResponse({"detail": "Authentication service unavailable"}, status_code=503)

        return await call_next(request)


def resolve_request_principal(token: str) -> Principal:
    with Session(engine) as session:
        return resolve_principal(token, session)


def current_user(request: Request) -> Principal:
    principal = getattr(request.state, "principal", None)
    if principal is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return principal


def require_role(role: Role):
    def check(user: Principal = Depends(current_user)) -> Principal:
        if user.role != role:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return check
