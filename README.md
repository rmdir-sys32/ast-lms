# AST LMS

FastAPI + Next.js LMS with Supabase and source-based AI quizzes.
# VIDEO : 


[Video Link](.google.com/file/d/16UUnzA8uxhgqMKu19qOKG6EnmckOJFGs/view?usp=sharing)
or : 
https://drive.google.com/file/d/16UUnzA8uxhgqMKu19qOKG6EnmckOJFGs/view?usp=sharing

## Local setup

You need Python 3.11 or newer, uv, Node.js 20.9 or newer, npm, pnpm 10.30.3, and a Supabase project with PostgreSQL access. An OpenRouter key and available model are required for AI generation. Check `python --version`, `uv --version`, `node --version`, and `pnpm --version` before starting.

1. Copy [backend/.env.example](backend/.env.example) to backend/.env. Set SUPABASE_URL, SUPABASE_ANON_KEY, DATABASE_URL, and OPENROUTER_API_KEY. The example selects the tested free model `nvidia/nemotron-3.5-super-vl:free`; paid model IDs are rejected. The frontend origin defaults to http://localhost:3000.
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

5. In a separate terminal at the repository root, install the frontend packages and start Next.js. Keep the backend terminal running as well.

   ~~~sh
   npm ci
   cd client
   pnpm install
   pnpm dev
   ~~~

Open the [LMS](http://localhost:3000), [interactive API docs](http://127.0.0.1:8000/docs), or [API health endpoint](http://127.0.0.1:8000/health).

The root launch scripts start **only the backend**: they change into `backend/`, run `uv sync --locked`, and launch Uvicorn with reload on port 8000. They do not start Next.js, apply SQL migrations, or populate accounts. Equivalent manual commands are `cd backend`, `uv sync --locked`, and `uv run uvicorn app.main:app --reload`. In another terminal, run `npm ci` at the repository root once, then `cd client`, `pnpm install`, and `pnpm dev`. Reuse running services instead of starting duplicate servers.

For a new checkout, copy the examples with `Copy-Item backend/.env.example backend/.env` and `Copy-Item client/.env.example client/.env.local` in PowerShell, or use `cp` in Bash. Do not overwrite configured local files. Use the PostgreSQL connection string supplied by Supabase, including SSL and an encoded password. Both applications must use the same Supabase project. Restart Next.js after changing its environment.

For Supabase bootstrap, apply `202612210001_profiles.sql` first, start the backend once to create LMS tables, stop it, apply the remaining files in `backend/supabase/migrations/` in filename order, then restart. Starting FastAPI alone does not run these SQL migrations. Create confirmed instructor/student Auth users after the initial migration so its trigger creates their profiles. In the trusted Supabase SQL or Table Editor, set the instructor's `user_profiles.role` to `instructor`, retain `student` for students, and set `display_name`. Profile IDs must equal Auth user UUIDs; users created before the trigger need matching profile rows inserted manually. Public signup metadata cannot grant instructor privileges. Use accounts and email addresses you control; ordinary Login works with these accounts, while demo Auto Login depends on separately provisioned demo accounts. Configure the Auth Site URL as `http://localhost:3000` when using signup confirmation.

Keep the database password and OpenRouter key in backend/.env. The browser only needs the Supabase project URL and publishable key. Keep real .env files out of Git.

## Feature flows

```mermaid
flowchart TD
  A[Instructor creates and publishes course] --> B[Add material dialog]
  B --> C[Upload PDF or DOCX]
  C --> D[Extract and store text]
  D --> E[Generate a new saved draft]
  F[Existing ready material] --> E
  E --> G[Review answers and source excerpts]
  G --> H[Approve questions]
  H --> I[Publish quiz]
```

Each successful generation appends a draft; previous quizzes remain.

```mermaid
flowchart LR
  A[Student catalog] --> B[Join with instructor key]
  B --> C[Course page]
  C --> D[Download materials]
  C --> E[Start timed quiz]
  E --> F[Submit answers]
  F --> G[Server grading]
  G --> H[Saved score and progress]
```

## Working

- Role-based course pages, owner-only roster, private materials and extraction, enrollment/leave/rejoin, saved drafts, approval/publication, timed attempts, grading and progress APIs.
- Live existing-PDF generation -> publication -> student submission returned 2/2 and persisted after reload.

## Not working / limitations

- Intermittent empty OpenRouter responses return 502; retry using existing material, retaining previous quizzes. Free providers can be rate-limited.
- No repeat attempt after submission; reopening shows the saved score. Expired attempts cannot be submitted.
- OCR for scanned PDFs is unavailable; use embedded PDF text or DOCX. General question editing is API-only.
- Clean Supabase bootstrap from an empty project is unverified.

Backend checks, from backend/: uv run python -m unittest discover -s tests -v.

## Frontend checks and source organization

From `client/`, run `pnpm exec tsc --noEmit`, `pnpm lint`, `node scripts/check-quiz-contract.cjs`, and `pnpm build`. The contract check uses request stubs without network calls. `pnpm start` serves an existing production build; FastAPI must run separately.

## Architecture

```mermaid
flowchart LR
  R[Next.js routes] --> V[Views]
  V --> C[Controllers]
  C --> M[Models and API contracts]
  M --> A[FastAPI authorization and workflows]
  A --> S[Supabase database and private Storage]
  A --> O[OpenRouter generation]
```

Frontend folders: `client/app/`, `client/views/`, `client/controllers/`, `client/models/`. FastAPI owns permissions, evidence validation, deadlines, and grading. See [MVC guidelines](AGENTS.md).

## Project documentation

- [Backend setup and API notes](backend/README.md)
- [Frontend setup](client/README.md)
- [Architecture](docs/architecture.md)
- [Requirements checklist](docs/checklist.md)
- [Backend Theory, diagrams, and failure log](docs/Backend%20Theory.md)
- [Progress and handoff](docs/progress.md)
