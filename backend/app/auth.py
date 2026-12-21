from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client
from sqlmodel import Session

from app.config import settings
from app.database import get_session
from app.models import Role, UserProfile

bearer = HTTPBearer(auto_error=False)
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


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> Principal:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        auth_user = get_supabase().auth.get_user(credentials.credentials).user
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc
    profile = session.get(UserProfile, UUID(auth_user.id))
    if profile is None:
        raise HTTPException(status_code=403, detail="No application role is assigned to this account")
    return Principal(id=profile.id, role=profile.role, display_name=profile.display_name)


def require_role(role: Role):
    def check(user: Principal = Depends(current_user)) -> Principal:
        if user.role != role:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return check
