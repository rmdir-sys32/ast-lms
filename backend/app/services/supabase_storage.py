import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from fastapi import HTTPException

from app.config import settings


def _request(method: str, key: str, token: str, content: bytes | None = None, mime_type: str | None = None):
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Supabase Storage is not configured")
    bucket = quote(settings.storage_bucket, safe="")
    object_key = quote(key, safe="/")
    url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{object_key}"
    headers = {
        "Authorization": f"Bearer {token}",
        "apikey": settings.supabase_anon_key,
    }
    if mime_type:
        headers["Content-Type"] = mime_type
    if method == "POST":
        headers["x-upsert"] = "false"
    request = Request(url, data=content, headers=headers, method=method)
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise HTTPException(status_code=403, detail="Storage access is not allowed for this account") from exc
        try:
            error = json.loads(exc.read())
        except (ValueError, OSError):
            error = {}
        missing_object = isinstance(error, dict) and (
            str(error.get("statusCode")) == "404" or error.get("code") == "NoSuchKey"
        )
        if exc.code == 404 or (method == "GET" and missing_object):
            raise HTTPException(status_code=404, detail="Stored material was not found") from exc
        raise HTTPException(status_code=502, detail="Supabase Storage request failed") from exc
    except (TimeoutError, URLError) as exc:
        raise HTTPException(status_code=502, detail="Supabase Storage is unavailable") from exc


def upload_object(key: str, token: str, content: bytes, mime_type: str) -> None:
    _request("POST", key, token, content, mime_type)


def download_object(key: str, token: str) -> bytes:
    _, content = _request("GET", key, token)
    return content


def delete_object(key: str, token: str) -> None:
    delete_objects([key], token)


def delete_objects(keys: list[str], token: str) -> None:
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Supabase Storage is not configured")
    bucket = quote(settings.storage_bucket, safe="")
    url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}"
    request = Request(
        url,
        data=json.dumps({"prefixes": keys}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "apikey": settings.supabase_anon_key,
            "Content-Type": "application/json",
        },
        method="DELETE",
    )
    try:
        with urlopen(request, timeout=30):
            return
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail="Stored file could not be deleted") from exc
    except (TimeoutError, URLError) as exc:
        raise HTTPException(status_code=502, detail="Supabase Storage is unavailable") from exc
