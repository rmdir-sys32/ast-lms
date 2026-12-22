# AST backend

FastAPI backend for the AI-powered LMS. Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) are required. Supabase provides authentication and hosted PostgreSQL. The frontend sends a Supabase access token as `Authorization: Bearer <token>`; the API verifies it with Supabase Auth and looks up the user's application role in `user_profiles` before serving protected routes.

## Local setup

1. Install Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/), create a Supabase project, and copy `.env.example` to `.env`.
2. Fill in `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL` from the project settings. Add `OPENROUTER_API_KEY` for quiz generation. Keep `.env` out of Git.
3. Create three users in Supabase Auth and assign their UUIDs and roles in `user_profiles` (`instructor`, `student`, `student`). Roles must be assigned by a trusted project administrator; do not accept role choice from public signup metadata.
4. Apply `supabase/migrations/202612210001_profiles.sql` to create the profile table and signup trigger.
5. Start the API once from the repository root so SQLModel creates the remaining LMS tables:

PowerShell:

```powershell
.\run.ps1
```

Bash:

```bash
bash ./run.sh
```

6. Apply the remaining SQL files in `supabase/migrations/` to align the role/material columns and create the private `course-materials` bucket with owner/enrollment policies. The backend forwards the signed-in user's Supabase token to Storage; no service-role key is needed. Restart the API after migration.

The API exposes `GET /health`, authenticated `GET /api/me`, role dashboards, course create/edit/publish and enrollment routes, private material upload/list/rename/download/delete routes, instructor quiz/question authoring, approval, publication, and saved-quiz deletion routes, student quiz attempts/results/progress, and instructor-only `POST /api/v1/quizzes/generate`. Deleting an owned quiz also deletes its questions, attempts, and answers; it keeps the source course material. Each course gets a persistent `AST-...` passkey. Instructor course responses include it; public/student catalog responses omit it. Students must POST `{"passkey":"AST-..."}` to `/api/courses/{course_id}/enroll`. AI generation accepts PDF, DOCX, or TXT uploads up to 15 MB, requires the instructor-owned `course_id`, saves the source document and extracted chunks as a private course material, then returns validated multiple-choice questions. Interactive API docs are at `http://127.0.0.1:8000/docs`.

Configure OpenRouter in `.env`: set `OPENROUTER_API_KEY`, choose a free `DEFAULT_QUIZ_MODEL` (the example uses `nvidia/nemotron-3.5-super-vl:free`), and optionally set comma-separated free-model IDs in `FALLBACK_MODELS`. The backend rejects paid default, fallback, and per-request model IDs. `openrouter/free` is also accepted, but its dynamic provider selection returned an empty response in a live check; the explicit free model above generated a saved quiz successfully. Free endpoints may still return 429 or empty responses under load. There is no paid fallback. `OPENROUTER_BASE_URL` defaults to `https://openrouter.ai`; the client appends `/api/v1` when needed. Use `uv sync --locked` to install the complete LMS backend, including Supabase and PostgreSQL dependencies.

Run the backend unit and ASGI integration checks from `backend/`:

```powershell
uv run python -m unittest discover -s tests -v
```

## Current setup status

Course and private material routes, PDF/DOCX/TXT extraction, quiz/question authoring and approval, publication guards, timed attempts, grading, basic progress, and OpenRouter-backed quiz generation are implemented. AI source uploads are persisted to the selected instructor-owned course in private Supabase Storage before generation. OpenRouter credentials and model names must be set in `.env` before AI generation can be used. The MVP accepts PDF and DOCX for the standard saved-material route; legacy DOC, OCR, self-service signup, multiple scored attempts, and richer analytics are out of scope.

Versions are pinned in `pyproject.toml` and `uv.lock`. API keys and uploaded documents must not be committed. Supabase service role keys must never be sent to the browser.
