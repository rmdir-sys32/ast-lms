from collections import OrderedDict
from threading import Lock
from time import monotonic
from uuid import UUID

from sqlmodel import Session, select

from app.models import Material
from app.views.course import MaterialView


_cache: OrderedDict[UUID, tuple[float, tuple[MaterialView, ...]]] = OrderedDict()
_lock = Lock()
_TTL_SECONDS = 30
_MAX_COURSES = 128


def list_cached_materials(course_id: UUID, session: Session) -> tuple[MaterialView, ...]:
    with _lock:
        cached = _cache.get(course_id)
        if cached and monotonic() < cached[0]:
            _cache.move_to_end(course_id)
            return cached[1]
        rows = session.exec(select(Material).where(
            Material.course_id == course_id
        ).order_by(Material.created_at)).all()
        materials = tuple(MaterialView.model_validate(row) for row in rows)
        _cache[course_id] = (monotonic() + _TTL_SECONDS, materials)
        _cache.move_to_end(course_id)
        if len(_cache) > _MAX_COURSES:
            _cache.popitem(last=False)
        return materials


def invalidate_material_list(course_id: UUID) -> None:
    with _lock:
        _cache.pop(course_id, None)
