# AST LMS

AST LMS is a learning management system for instructors and students. Instructors publish courses, share joining codes, upload private materials, and generate quiz drafts with AI. Students join with a code, read course materials, take timed quizzes, and view their progress.

## What works today

| Area | Current capability |
| --- | --- |
| Accounts | Supabase email/password authentication and separate instructor and student dashboards. New application profiles default to student. Instructor roles are assigned by a trusted administrator. |
| Courses | Instructors can create, edit, publish, and delete their own courses. Published courses appear in the authenticated catalog. |
| Enrollment | Each course has a randomly generated joining code with database-enforced uniqueness. A student can join with the code, leave, and rejoin using the same code. Leaving revokes access. Rejoining preserves quiz history and deadlines. |
| Members | The instructor course page has a Members tab wired to the owner-only roster API. It shows the active member count, display name and original enrollment date. |
| Materials | Instructors can upload, list, rename, download, and delete private PDF and DOCX files. The backend extracts text with source locations and caches authorized material listings for 30 seconds per process. A material linked to a quiz question cannot be deleted while that reference exists. |
| AI quizzes | OpenRouter generates questions from extracted document text. Each successful generation creates a new, unapproved draft linked to stored source excerpts. The course page lists saved quizzes. |
| Quiz authoring | The API supports question editing, evidence validation, approval, and publication. A course must be published and its quiz questions approved before the quiz can go live. Published quizzes are locked against edits. |
| Assessment | Students get one timed attempt per quiz. The server saves shuffled question and option order, checks the deadline, grades the submission, and records progress. Student responses omit the answer key. |

## Architecture

- **Frontend** in [client/](client/) uses Next.js, React, and TypeScript. It reads the Supabase session, sends the user's bearer token, and forwards /api requests to FastAPI through a Next.js rewrite.
- **Backend** in [backend/](backend/) uses FastAPI, SQLModel, and Pydantic. It checks the user's role, course ownership, and enrollment and controls quiz publication, attempt deadlines, and scoring.
- **Supabase** provides Auth, PostgreSQL, and the private course-materials bucket. PostgreSQL stores course records, quiz drafts, quiz attempts, and extracted text. Storage holds the original files and evaluates policies against the user's token.
- **OpenRouter** serves the configured AI model through the OpenAI Python SDK. PyMuPDF and python-docx extract text before the provider call.

## Local setup

You need Python 3.11 or newer, uv, Node.js 20.9 or newer, npm, pnpm 10.30.3, and a Supabase project with PostgreSQL access. An OpenRouter key and available model are required for AI generation. Check `python --version`, `uv --version`, `node --version`, and `pnpm --version` before starting.

1. Copy [backend/.env.example](backend/.env.example) to backend/.env. Set SUPABASE_URL, SUPABASE_ANON_KEY, and DATABASE_URL. The frontend origin defaults to http://localhost:3000.
2. Copy [client/.env.example](client/.env.example) to client/.env.local. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY. AST_API_ORIGIN defaults to http://127.0.0.1:8000.
3. For a new Supabase project, apply the initial profile migration, start the backend once to create the LMS tables, then apply the remaining SQL migrations in filename order. Follow the [backend setup guide](backend/README.md) for the migration sequence. Assign the instructor role through a trusted administrator.
4. Start the backend from the repository root using the matching command.

   **PowerShell**

   ~~~powershell
   .\run.ps1
   ~~~

   **Bash**

   ~~~bash
   bash ./run.sh
   ~~~

5. In a separate terminal at the repository root, install the frontend packages and start Next.js.

   ~~~sh
   npm ci
   cd client
   pnpm install
   pnpm dev
   ~~~

Open the [LMS](http://localhost:3000), [interactive API docs](http://127.0.0.1:8000/docs), or [API health endpoint](http://127.0.0.1:8000/health).

The root launch scripts start **only the backend**: they change into `backend/`, run `uv sync --locked`, and launch Uvicorn with reload on port 8000. They do not start Next.js, apply SQL migrations, or populate accounts. Equivalent manual commands are `cd backend`, `uv sync --locked`, and `uv run uvicorn app.main:app --reload`. Reuse running services instead of starting duplicate servers.

For a new checkout, copy the examples with `Copy-Item backend/.env.example backend/.env` and `Copy-Item client/.env.example client/.env.local` in PowerShell, or use `cp` in Bash. Do not overwrite configured local files. Use the PostgreSQL connection string supplied by Supabase, including SSL and an encoded password. Both applications must use the same Supabase project. Restart Next.js after changing its environment.

For Supabase bootstrap, apply `202612210001_profiles.sql` first, start the backend once to create LMS tables, stop it, apply the remaining files in `backend/supabase/migrations/` in filename order, then restart. Starting FastAPI alone does not run these SQL migrations. Create confirmed instructor/student Auth users after the initial migration so its trigger creates their profiles. In the trusted Supabase SQL or Table Editor, set the instructor's `user_profiles.role` to `instructor`, retain `student` for students, and set `display_name`. Profile IDs must equal Auth user UUIDs; users created before the trigger need matching profile rows inserted manually. Public signup metadata cannot grant instructor privileges. Use accounts and email addresses you control; ordinary Login works with these accounts, while demo Auto Login depends on separately provisioned demo accounts. Configure the Auth Site URL as `http://localhost:3000` when using signup confirmation.

Keep the database password and OpenRouter key in backend/.env. The browser only needs the Supabase project URL and publishable key. Keep real .env files out of Git.

## AI quiz generation

Set OPENROUTER_API_KEY and DEFAULT_QUIZ_MODEL in backend/.env. The default is the OpenRouter free model router, and FALLBACK_MODELS should contain only free model IDs. Free models can be rate-limited. The service does not automatically fall back to a paid model. Model availability changes, so the [free model guide](docs/openrouter-free-models.md) records a catalog snapshot and provider checks.

Send multipart data to POST /api/v1/quizzes/generate with course_id and either a new file or an existing material_id. Optional fields are num_questions, difficulty, and model. The API accepts PDF, DOCX, and UTF-8 TXT uploads for generation. It saves a new upload as course material before calling the model, validates the generated questions, and checks that each source excerpt matches stored text.

The response includes quiz_id and material_id. Generating again from the same material adds another draft and preserves older quizzes. A failed provider request can leave the uploaded material available for another generation attempt. The instructor must approve the draft questions and publish the quiz before students can take it.

## Evaluator walkthrough

1. Log in as an instructor, create and publish a course, then click its name to open `/dashboard/courses/<course UUID>`.
2. Under **Materials**, click **Add material** to open the upload dialog. Upload a text-based PDF/DOCX and check its extraction status.
3. Generate from the ready material, choosing count and difficulty; alternatively enable generation during upload. Each successful generation appends a new saved draft without replacing previous quizzes.
4. Open **Quizzes**, review questions, answers, and source excerpts, approve each question, then publish. The course must be published first. Published quizzes become read-only.
5. Copy the joining key from course settings. In a separate browser profile, log in as a student and enroll from the catalog. Open the course for materials and quizzes. The owner-only **Members** tab shows active enrollments to the instructor.
6. Start a quiz, answer, and submit. The server grades it; reopening the submitted quiz shows the saved result.

Existing-material PDF generation → saved draft → approval → publication → student submission was verified live with a **2/2** score that persisted after reload. Later generation calls returned intermittent **502 / empty OpenRouter response** errors. Keep the existing material/quizzes, inspect provider logs/configuration, and retry generation from the existing material rather than uploading duplicates. This verification does not establish a clean installation from an empty Supabase project.

## Main API routes

Protected routes require a Supabase bearer token.

| Workflow | Route |
| --- | --- |
| Identity | GET /api/me |
| Published catalog and instructor-owned courses | GET /api/courses and GET /api/courses/instructor |
| Active course roster | GET /api/courses/{course_id}/members |
| Join or rejoin with a passkey | POST /api/courses/{course_id}/enroll |
| Leave a course | DELETE /api/courses/{course_id}/enrollment |
| Upload or list course materials | POST or GET /api/courses/{course_id}/materials |
| Download a material | GET /api/materials/{material_id}/download |
| Generate a draft | POST /api/v1/quizzes/generate |
| List course quizzes | GET /api/courses/{course_id}/quizzes |
| Start or resume an attempt | POST /api/quizzes/{quiz_id}/attempts |
| Submit an attempt | POST /api/attempts/{attempt_id}/submit |
| View student progress | GET /api/student/progress |

See the interactive API docs for course and quiz administration, approval routes, and request schemas.

## Checks and current limits

- The last recorded backend run passed **46 tests**. Run them from backend/ with the command below. Tests cover API permissions, roster visibility, document extraction, quiz rules, and mocked AI generation.
- The instructor UI supports saved-draft review, per-question approval, and publication. General question editing is available through the API.
- Scanned PDFs require OCR. The current extractor reads embedded text. The standard upload UI accepts PDF and DOCX.
- PostgreSQL and Storage do not share a transaction. A failure after Storage deletion can leave a database record without its original file. The audit documents this recovery gap.
- Existing-material generation, approval, publication, student grading, and result persistence were verified live. Clean Supabase bootstrap from an empty project remains unverified; repeated provider generation can fail as described above.

~~~sh
cd backend
uv run python -m unittest discover -s tests -v
~~~

## Frontend checks and source organization

From `client/`, run `pnpm exec tsc --noEmit`, `pnpm lint`, `node scripts/check-quiz-contract.cjs`, and `pnpm build`. The contract check uses request stubs without network calls. `pnpm start` serves an existing production build; FastAPI must run separately.

Frontend models/data contracts live in `client/models/`, state/actions in `client/controllers/`, rendering in `client/views/`, and thin routes in `client/app/`. Backend authorization, extraction, source validation, deadlines, and grading remain server-authoritative. See [repository guidelines](AGENTS.md) for MVC boundaries.

## Project documentation

- [Backend setup and API notes](backend/README.md)
- [Frontend setup](client/README.md)
- [Architecture](docs/architecture.md)
- [Requirements checklist](docs/checklist.md)
- [Backend Theory, diagrams, and failure log](docs/Backend%20Theory.md)
- [Progress and handoff](docs/progress.md)
