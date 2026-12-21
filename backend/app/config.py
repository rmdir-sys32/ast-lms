import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    supabase_url: str | None
    supabase_anon_key: str | None
    database_url: str | None
    storage_bucket: str
    frontend_origin: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            supabase_url=os.getenv("SUPABASE_URL"),
            supabase_anon_key=os.getenv("SUPABASE_ANON_KEY"),
            database_url=os.getenv("DATABASE_URL"),
            storage_bucket=os.getenv("SUPABASE_STORAGE_BUCKET", "course-materials"),
            frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
        )


settings = Settings.from_env()
