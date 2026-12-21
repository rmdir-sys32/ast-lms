# AST backend

FastAPI backend for the AI-powered LMS. Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) are required. Supabase provides authentication and hosted PostgreSQL. The frontend sends a Supabase access token as `Authorization: Bearer <token>`; the API verifies it with Supabase Auth and looks up the user's application role in `user_profiles` before serving protected routes.

## Local setup

1. Create a Supabase project and copy `.env.example` to `.env`.
2. Fill in `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL` from the project settings. Keep `.env` out of Git.
3. Create three users in Supabase Auth and assign their UUIDs and roles in `user_profiles` (`instructor`, `student`, `student`). Roles must be assigned by a trusted project administrator; do not accept role choice from public signup metadata.
4. Create a private Storage bucket named by `SUPABASE_STORAGE_BUCKET` (default `course-materials`). Storage authorization and upload routes are still to be implemented.
5. Start the API from the repository root:

PowerShell:

```powershell
.\backend\run.ps1
```

Bash:

```bash
bash ./backend/run.sh
```

The API exposes `GET /health`, authenticated `GET /api/me`, and the role-guarded `GET /api/instructor/dashboard`. Interactive API docs are at `http://127.0.0.1:8000/docs`.

## Current setup status

Core SQLModel entities and role checks are scaffolded. Course, material, quiz, attempt, and progress routes; private Storage operations; PDF/DOCX extraction; and AI generation are pending. The selected AI provider is intentionally not integrated yet. The MVP accepts PDF and DOCX; legacy DOC, OCR, self-service signup, multiple scored attempts, and richer analytics are out of scope.

Versions are pinned in `pyproject.toml` and `uv.lock`. API keys and uploaded documents must not be committed. Supabase service role keys must never be sent to the browser.
