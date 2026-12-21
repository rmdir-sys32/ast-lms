# AST backend

FastAPI backend for the AI-powered LMS. Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) are required. Supabase provides authentication and hosted PostgreSQL. The frontend sends a Supabase access token as `Authorization: Bearer <token>`; the API verifies it with Supabase Auth and looks up the user's application role in `user_profiles` before serving protected routes.

## Local setup

1. Create a Supabase project and copy `.env.example` to `.env`.
2. Fill in `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL` from the project settings. Keep `.env` out of Git.
3. Create three users in Supabase Auth and assign their UUIDs and roles in `user_profiles` (`instructor`, `student`, `student`). Roles must be assigned by a trusted project administrator; do not accept role choice from public signup metadata.
4. Apply `supabase/migrations/202612210001_profiles.sql` to create the profile table and signup trigger.
5. Start the API once from the repository root so SQLModel creates the remaining LMS tables:

PowerShell:

```powershell
.\backend\run.ps1
```

Bash:

```bash
bash ./backend/run.sh
```

6. Apply the remaining SQL files in `supabase/migrations/` to align the role/material columns and create the private `course-materials` bucket with owner/enrollment policies. The backend forwards the signed-in user's Supabase token to Storage; no service-role key is needed. Restart the API after migration.

The API exposes `GET /health`, authenticated `GET /api/me`, role dashboards, course create/edit/publish and enrollment routes, private material upload/list/rename/download/delete routes, instructor quiz/question authoring and approval routes, and student quiz attempts, results, and progress. Uploads accept PDF and DOCX up to 15 MB and retain extraction status and source chunks. Interactive API docs are at `http://127.0.0.1:8000/docs`.

Run the backend unit and ASGI integration checks from `backend/`:

```powershell
uv run python -m unittest discover -s tests -v
```

## Current setup status

Course and private material routes, PDF/DOCX extraction, quiz/question authoring and approval, publication guards, timed attempts, grading, and basic progress are implemented. AI question generation remains pending because its provider has not been selected. The MVP accepts PDF and DOCX; legacy DOC, OCR, self-service signup, multiple scored attempts, and richer analytics are out of scope.

Versions are pinned in `pyproject.toml` and `uv.lock`. API keys and uploaded documents must not be committed. Supabase service role keys must never be sent to the browser.
