from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def is_free_quiz_model(model: str) -> bool:
    normalized = model.strip()
    return normalized == "openrouter/free" or normalized.endswith(":free")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    database_url: str | None = None
    storage_bucket: str = "course-materials"
    frontend_origin: str = "http://localhost:3000"

    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai"
    default_quiz_model: str = "nvidia/nemotron-3.5-super-vl:free"
    fallback_models: str = ""
    app_url: str = "http://localhost:3000"
    app_name: str = "AST LMS"

    max_upload_bytes: int = 15 * 1024 * 1024
    document_chunk_chars: int = 1200
    max_quiz_source_chars: int = 60000

    @field_validator("default_quiz_model")
    @classmethod
    def require_free_default_model(cls, value: str) -> str:
        if not is_free_quiz_model(value):
            raise ValueError("DEFAULT_QUIZ_MODEL must be openrouter/free or end in :free")
        return value.strip()

    @field_validator("fallback_models")
    @classmethod
    def require_free_fallback_models(cls, value: str) -> str:
        models = [model.strip() for model in value.split(",") if model.strip()]
        paid_models = [model for model in models if not is_free_quiz_model(model)]
        if paid_models:
            raise ValueError("FALLBACK_MODELS may contain only openrouter/free or model IDs ending in :free")
        return ",".join(models)

    @property
    def openrouter_api_base_url(self) -> str:
        base_url = self.openrouter_base_url.rstrip("/")
        return base_url if base_url.endswith("/api/v1") else f"{base_url}/api/v1"

    @property
    def fallback_model_list(self) -> list[str]:
        return [model.strip() for model in self.fallback_models.split(",") if model.strip()]


settings = Settings()
