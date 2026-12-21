# Backend progress

- FE/BE: [done] Stack: Supabase Auth + PostgreSQL + private Supabase Storage. PDF/DOCX scope; legacy DOC excluded. AI provider remains open.
- FE/BE: [done] Pinned dependencies and refreshed `uv.lock`; backend currently has Supabase token verification, `user_profiles` roles, eight LMS entities, `/health`, `/api/me`, and role-guarded `/api/instructor/dashboard`.
- BE: [done] User's latest direction: implement all required roles/endpoints using MVC architecture.
- FE/BE: [done] Existing code is not yet MVC and does not yet implement course/material/quiz/attempt/progress workflows. Auth users and role profiles need Supabase project setup; no project credentials are in this workspace.
- BE: [done] Next pickup: split into models, services, controllers/routers; implement role-protected CRUD and publication, private material upload/download + PDF/DOCX extraction, student catalog/enrollment, quiz review/approval, timed attempts/scoring/progress. Add Supabase SQL policies/demo role provisioning instructions and API acceptance checks.

## Login and signup navigation fix

Verified on 2026-12-21 with Next.js 16.5.3 and the running local development server.

### Changes

- FE: [done] Added `export const instant = false` to the Server Component pages for `/login` and `/signup`, following the installed Next.js guidance for opting individual segments out of instant-navigation validation.
- FE: [done] Kept route files thin and moved page presentation into `client/views/login-view.tsx` and `client/views/signup-view.tsx`.
- FE: [done] Shared the authentication page shell through `client/views/auth-layout.tsx`.
- FE: [done] Connected Sign up to `/signup` and Sign in to `/login` using Next.js links.

### Verification

| Check | Result |
| --- | --- |
| TypeScript, `tsc --noEmit` from `client/` | Passed |
| ESLint on both route pages, views, and authentication form components | Passed |
| Open `/login` directly in a browser | Login content rendered; no console errors |
| Open `/signup` directly in a browser | Signup content rendered; no console errors |
| Click Sign in from signup | Reached `/login`; heading visible; no error dialog |
| Click Sign up from login | Reached `/signup`; heading visible; no error dialog |
| Console after navigation between both pages | Zero errors and warnings |

### Limits

The explicit opt-out disables instant-navigation validation for these two page segments. The underlying reason the validator dropped the original segment has not been established. The earlier Server Component change alone did not resolve the reported warning.

These checks cover page rendering and navigation. Authentication submissions, OAuth, account creation, and production builds were not verified in this change.

## Supabase SSR setup

- FE: [done] Added the supplied project URL and publishable key to ignored `client/.env.local`, with placeholders in the tracked `client/.env.example`.
- FE: [done] Added browser and server clients in `client/utils/supabase/` and shared environment validation.
- FE: [done] Added `client/proxy.ts`, the Next.js 16 request handler convention, to invoke session refresh using `auth.getClaims()`. The helper updates request and response cookies and forwards SSR cache protection headers.
- FE: [done] The package installation was run at the repository root. Updated Turbopack's root to include those dependencies and documented installation in `client/README.md`. Root dependencies remain in the root package manifest and lockfile.
- REPO: [done] Added a root ignore rule for `node_modules`.
- FE: [done] Verified TypeScript and targeted ESLint checks. Loaded `/login` and `/signup` in a browser after the configuration change; both rendered with zero console errors or warnings. Confirmed `.env.local` is ignored by Git.
- FE: [done] Session refresh with an actual expired session, database access, and login/signup submissions remain unverified. This setup supplies auth infrastructure; the forms still need authentication controllers and submission handlers.


## Authentication UI defaults

- FE: [done] Replaced Acme branding with AST LMS. Login is prefilled with the requested public demo values `admin` / `admin`. These values do not represent a provisioned Supabase account.
- FE: [done] Removed Apple sign-in and disabled Google sign-in on both forms using a shared button. Google OAuth needs provider credentials and redirect configuration in Supabase and Google Cloud.
- FE: [done] Added descriptive form placeholders and autocomplete attributes. Signup credentials remain empty because no new account email was provided.
- FE: [done] Added a shared form controller that prevents default submission and displays the pending authentication status, keeping entered credentials out of URL query strings.
- FE: [done] Browser checks confirmed AST LMS branding, no Apple button, a disabled Google button on both routes, login defaults, and submission feedback without URL changes. Targeted ESLint checks passed.

## Authentication checkpoints

FE: Updated login defaults to admin@gmail.com / admin, restored email input validation, and preserved AST LMS branding with Google disabled on both forms.
FE: Connected the authentication model to Supabase signInWithPassword/signUp and the controller to pending state, duplicate-submission prevention, password confirmation checks, provider errors, and success feedback; verification pending.
FE: Log every completed step as a single-line checkpoint in docs/progress.md for agent handoff; live account provisioning and Google OAuth configuration remain external dependencies.
FE: TypeScript and targeted ESLint passed for the connected auth forms, controller, and model.
FE: Browser login defaults are admin@gmail.com / admin; Google is disabled; live Supabase password login returned Invalid login credentials, restored the submit button, and left the URL query empty.
FE: The supplied account credentials are not accepted by Supabase; create/reset the account in Supabase Authentication before expecting login success. No account or role was provisioned by this change.
FE: Signup renders and rejects mismatched passwords locally with Passwords do not match; Google stays disabled and no credentials enter the URL. Actual signup and successful authenticated-session refresh remain unverified.
FE/BE: In Supabase Authentication > Users, create/reset admin@gmail.com with a password accepted by the project's policy; then retry login. Configure role separately in user_profiles. Google OAuth remains disabled pending provider setup.
FE: Updated client setup documentation for connected auth and added the checkpoint convention to root AGENTS.md so subsequent agents follow the same progress log.
FE/BE: Backend startup fix: removed SQLModel FK resolution to Supabase-managed auth.users and stored role/status enums as strings; configured .env now loads, and create_all completed against the configured PostgreSQL project. Signup migration and live role authorization still pending.
FE: Retried Supabase login for admin@gmail.com with the corrected password admin123; Supabase returned Invalid login credentials, so the account/password pair still does not match the configured project.
FE: In Supabase Authentication > Users, confirm admin@gmail.com exists in this project and reset its password to admin123, then retry /login.
FE: Supabase login now accepts admin@gmail.com / admin123; browser reports Signed in successfully and stays on /login. Authentication works; post-login dashboard navigation is not yet implemented.
BE: Supabase query found admin@gmail.com in Auth, but no matching public.user_profiles row and no auth metadata role; app RBAC cannot resolve the account until a trusted instructor/student profile is provisioned.
FE: Removed email/password defaults from login; existing account password is admin123 per user update.
FE/BE: No Supabase MCP or service-role key is available in this session; cannot assign the Supabase auth user an instructor/student role directly. Logged-in admin currently has no user_profiles record per prior database lookup.
FE/BE: Supabase MCP migration confirmed role enum {instructor, student}; installed auth signup trigger to assign student profiles and provisioned the existing admin@gmail.com account as instructor. Verified profile role and trigger.
FE: Removed all email/password prefill from login and signup; login uses the current password admin123 per user instruction.
FE: Login now redirects to /dashboard after Supabase sign-in; confirmed in browser with admin@gmail.com / admin123.
FE/BE: Added role-aware /dashboard for instructor/student panels, sign-out, and explicit missing-role setup feedback; client reads role from authenticated FastAPI /api/me.
FE/BE: TypeScript and targeted ESLint pass; authenticated browser reaches /dashboard. Account currently has no user_profiles row, so admin/student panel cannot resolve until instructor role is inserted for its auth UUID.
FE/BE: Supabase MCP is unavailable and backend credentials contain no service-role key; cannot safely provision the missing instructor role from this environment. Run SQL in Supabase SQL Editor: insert into public.user_profiles (id, role, display_name) select id, 'instructor', 'Admin' from auth.users where email = 'admin@gmail.com' on conflict (id) do update set role = excluded.role, display_name = excluded.display_name; then refresh /dashboard.
FE: Redesigned shared login/signup shell to client/docs/design.md: split blue/white layout, AST LMS mark, Inter hierarchy, 8px spacing basis, 15px controls/card, subdued orbital geometry.
FE: Browser-loaded /login and /signup with brand, form, and disabled Google state visible; Apple absent and no browser console errors. TypeScript and targeted ESLint passed.
FE/BE: Auth endpoints and backend role provisioning remain as previously recorded; this visual redesign did not change auth behavior.
FE: Auto Login clicked in browser and authenticated the demo admin, redirecting to /dashboard; TypeScript and targeted ESLint pass.
FE/BE: Dashboard did not render Instructor panel during the 12-second check; inspect browser snapshot/status for backend /api/me response and resolve before claiming role panel works.
FE/BE: Backend API started successfully on port 8000 and /health returned ok; existing Next.js dev server is already running on port 3000. Supabase admin profile is instructor and new signups default to student. Next checklist work: course creation/publication, then private PDF/DOCX upload/extraction.
FE: Changed demo login shortcuts to instructor@astconsulting.in and student@astconsulting.in; both use current demo password admin123 and enter the shared role-aware dashboard.
FE/BE: Added role-guarded FastAPI GET /api/student/dashboard to pair with the existing instructor dashboard endpoint.
BE: Verify both Supabase users exist, their passwords match, and profile roles are instructor/student; check user clarification for �Mario run� before any Supabase migration action.
FE/BE: Role dashboard now requests /api/instructor/dashboard or /api/student/dashboard after resolving /api/me, so panel access uses FastAPI role guards.
FE/BE: TypeScript and targeted ESLint pass after adding role endpoint routing.
FE: Instructor Auto Login for instructor@astconsulting.in did not authenticate in browser; inspect /login status. Role account provisioning and password validation remain needed before panel verification.
BE: Corrected the demo role profiles through Supabase MCP: instructor@astconsulting.in=instructor; student@astconsulting.in=student. Auth users exist. Password validity still requires interactive sign-in; next checklist item remains instructor course create/publish, then material upload/extraction.
FE/BE: Created instructor@astconsulting.in and student@astconsulting.in through Supabase Auth signup using demo password admin123, then upserted public.user_profiles with instructor/student roles and created_at; verified both role rows.
FE: Supabase Auth accounts exist for instructor@astconsulting.in and student@astconsulting.in; role rows verified, password admin123, and email confirmation enabled for both demo users.
FE/BE: API responds at 127.0.0.1:8000/health; browser dashboard still reports Failed to fetch when calling profile API, investigate CORS/network before claiming role dashboards work.
FE/BE: User explicitly requested initial GitHub push to git@github.com:rmdir-sys32/ast-lms.git; repository had no commits/remotes. Root ignore rules exclude backend/client env files and dependencies.
- REPO: [verified] Initial commit preparation is staged only in the AST root repository; local .env files and pnpm runtime cache are excluded before commit.
FE/BE: Root AST commit created with project source and lockfiles; no inner client/backend repository commits were made.
FE: Expanded AST-root .gitignore for local env secrets, dependency trees, virtualenvs, caches, build output, logs, and browser artifacts while retaining .env.example files.
- REPO: [blocked] AST-root commit ce50f36 is on main and origin is git@github.com:rmdir-sys32/ast-lms.git; push was rejected because SSH authenticated as m-tabish without repository access. Add m-tabish as a collaborator or configure an authorized SSH identity, then run git -C E:\CODE\ast push -u origin main.
- REPO: [verified] Switched AST root origin to github-rmdir identity, verified SSH as rmdir-sys32, and pushed main successfully; local main tracks origin/main.
- REPO: [done] Updated root AGENTS.md to require a descriptive commit body alongside the subject; pushed commit f57c657 with a body via the RMDIR identity from AST root.
FE/BE: Added FastAPI authentication middleware for all /api/* routes: require Bearer token, verify it with Supabase Auth, resolve principal and role from PostgreSQL; route dependencies still enforce instructor/student role. [verified] unauthenticated /api/me returns 401 and app imports cleanly. Resource-level ownership/enrollment checks remain required as routes are added.
FE/BE: Added checkpoint area prefixes to AGENTS.md: FE for frontend, BE for backend, REPO for shared/repository work.
FE/BE: New progress entries use FE: for frontend and BE: for backend; use both prefixes when a checkpoint covers both.
- FE/BE: [verified] /api/me returns the authenticated profile role; frontend selects /api/instructor/dashboard or /api/student/dashboard accordingly. Direct dashboard UI check still reports Failed to fetch and needs CORS/network diagnosis.
- REPO: [done] Normalized all progress checkpoints to lead with FE:, BE:, FE/BE:, or RE: followed by status for quick scanning.
- BE: [done] Moved CORS outside AuthenticationMiddleware so preflight OPTIONS requests can reach CORSMiddleware before Bearer-token enforcement.
- BE: [done] AuthenticationMiddleware now passes OPTIONS through so CORS preflight can be answered before token checks; restarting API and rechecking preflight.
- BE: [verified] Python compileall passes after normalizing database role strings to the Role enum.
- FE/BE: [verified] CORS preflight on updated FastAPI returns 200; authenticated direct checks on the updated API returned 200 for /api/me plus the instructor-specific and student-specific dashboard endpoint with correct roles.
- FE/BE: [blocked] Browser still reaches the already-running stale API process on port 8000, which returns 500. Restart the existing backend process on 8000 to load CORS preflight and role enum fixes; no extra server is required. Same-origin Next.js API rewrite is in place.
- FE: [done] Same-origin dashboard API requests use the AST_API_ORIGIN Next.js rewrite; kept checkpoint in root docs/progress.md.
- REPO: [next] User instruction: make no backend code changes; record further backend findings or requests only in root docs/progress.md unless the user explicitly changes this scope.
- REPO: [next] Keep progress checkpoints local; commit and push only when a larger project section is complete.
- FE: [done] Deduplicated concurrent dashboard profile loads in client/models/profile-client.ts; React Strict Mode effect replay now shares one in-flight /api/me and role-dashboard request.
- FE: [verified] After deduplication, browser rendered the instructor panel and performance entries contained one /api/instructor/dashboard request for the page load.
- FE/BE: [verified] Restarted the stale API process on port 8000; /health returned 200, unauthenticated /api/me returned 401, and browser-origin OPTIONS preflight returned 200. Next checklist section is course/material flow; keep backend code unchanged unless the user explicitly opens that scope.
- FE: [next] Build the instructor course dashboard with create/publish actions through existing APIs; backend files remain out of scope.
- BE: [verified] Supabase already contains all nine required LMS tables: user_profiles, course, material, materialchunk, enrollment, quiz, question, attempt, answer. Three role profiles are seeded; other eight tables are empty. No duplicate entities/tables were added.
- BE: [done] Added Supabase RLS policy setup and cross-user/table/Storage denial checks to docs/checklist.md; noted FastAPI remains authoritative because direct PostgreSQL calls do not inherit browser RLS context.
- FE: [done] Added the instructor course dashboard with a Shadcn course table, draft creation and publish actions, responsive layout, and a catalog failure state; existing API GET /api/courses returns 500 in the running app, so course data flow remains blocked pending backend diagnosis.
- FE: [verified] Instructor dashboard passes TypeScript, targeted ESLint, and production build; rendered at desktop and 390px mobile widths, while live course API remains blocked by GET /api/courses 500.
BE: [verified] Fixed course catalog 500 by mapping SQLModel fields to deployed Postgres enums; added instructor-only owned-course listing endpoint. Authenticated browser received 200 from the new endpoint and DB enum query passed. FE: [next] Dashboard has a separate React Aria table runtime error (cell/column mismatch); frontend changes were reverted per owner instruction.
- FE: [verified] Removed the forced full-width dashboard override and restored the natural responsive max-width layout; confirmed normal rendering at 390px, 1440px, 1512px, 1728px, and 1875px, with no right strip or page overflow.
BE: [done] Added owned course edit plus private PDF/DOCX material upload/list/rename/download/delete, signature/15 MB validation, text extraction, stable source chunks, and extraction errors. Deployed private Storage bucket and owner/enrollment RLS policies via migrations. [verified] backend compile, DOCX extraction/signature checks, enum query, health, and OpenAPI upload route pass. FE: [next] Content agent wire course edit/material controls to these endpoints; instructor dashboard React Aria table error remains. Root agent must not edit frontend.
BE: [verified] Added structured unittest unit and ASGI integration suites for PDF/DOCX validation/extraction, role and enrollment authorization, CORS preflight, API auth, OpenAPI contracts, and student-to-instructor denial; all 15 checks pass. No live Supabase data is written by the tests.
- FE: [verified] Wired instructor course editing and private PDF/DOCX material list, upload, rename, download, and delete controls to the documented endpoints; live GET course/material reads return 200, mocked upload/rename/delete UI states pass, and no live data was mutated.
BE: [done] Added quiz/question authoring, source-evidence validation, instructor approval, published-course/all-approved publish guards, and frozen published quizzes. Added student-safe quiz reads, one persisted shuffled timed attempt per student/quiz, server-deadline expiry, validated atomic grading, and course progress. Added role enum alignment migration and README run order. [verified] 23 unit/ASGI checks pass; running API health/OpenAPI expose attempt and progress routes. AI generation remains [next] pending provider choice; FE route wiring stays with content agent.
- FE: [verified] Added Hugeicons to dashboard, course, material, login, signup, and Google sign-in actions; normalized the shared button radius to proportional 20% and matched Save/Cancel heights; TypeScript, targeted ESLint, and production build pass.
- REPO: [done] Grouped the pending backend course, material, and quiz implementation, migrations, tests, documentation, and related FE/BE checkpoints into one AST-root release commit.
FE: [next] Student dashboard remains placeholder; quiz attempt, result, and course progress bar UI are not wired. BE: [next] APIs are available at POST /api/quizzes/{quiz_id}/attempts, GET /api/attempts/{attempt_id}, POST /api/attempts/{attempt_id}/submit, and GET /api/student/progress. Live two-user quiz flow and real Supabase Storage upload/download plus cross-user denial checks remain unverified; AI generation awaits provider selection.
BE: [done] Integrated OpenRouter-backed instructor quiz generation at POST /api/v1/quizzes/generate; model/fallback slugs are env-configurable and model can be overridden per request. Added Pydantic Settings, PDF/DOCX/TXT extraction/chunking, strict JSON schema parsing, 429 backoff, and AI requirements manifest. [verified] 33 unit/ASGI tests, uv sync --locked, compileall, API health, and OpenAPI route pass. [blocked] OPENROUTER_API_KEY is not configured, so live upstream generation is unverified. AI upload stays in memory; saved course materials use private Supabase Storage.
BE: [done] AI quiz source uploads now require an instructor-owned `course_id` and persist the original file plus extracted chunks to private Supabase course materials before generation; TXT is included in the bucket MIME allowlist. [verified] 35 backend unit/ASGI tests pass, including owner checks and persistence handoff; compileall, `uv sync --locked`, and `/health` pass. Live OpenRouter call succeeded with `google/gemini-3.8-flash`; set the model explicitly to this available slug because the former 2.5 Flash slug is retired. Capped output tokens by requested question count after OpenRouter rejected the SDK 65,536-token default. Full authenticated upload through Supabase Storage remains unverified.
- FE: [verified] Replaced the student dashboard placeholder with published catalog/enrollment, materials, quizzes, timed attempts, saved results, and progress UI; mocked accessible quiz submission/retry and live read-only student catalog/progress checks passed at 390px and desktop. TypeScript, targeted ESLint, production build, and design detector pass; buttons use Shadcn rounded-md.
- REPO: [done] Installed uxui-principles globally and installed the sickn33 brainstorming skill at pinned v23.0.0 in the global Codex skill directory; gh CLI was unavailable, so the pinned contents were downloaded directly.
BE: [done] Added permanent generated course passkeys; only instructor course responses expose them, and student enrollment now requires the matching passkey. Applied/backfilled Supabase migration `202612220006_course_passkeys.sql`; verified the existing course has a populated valid-format key without revealing it. [verified] 38 backend tests, compileall, and `uv sync --locked` pass. FE: [next] Add passkey display/share on instructor course views and passkey input on student enrollment; no frontend files were edited.
FE: [blocked] Reported `/api/materials/ux-material/download` 422 because `ux-material` is not a UUID; download route requires the material UUID returned by `GET /api/courses/{course_id}/materials`. No `ux-material` literal exists in current client source; only a dated prior Playwright console log contains it. Content agent should verify current rendered material data/stale client state; backend route contract is correct.
BE: [done] Added `docs/openrouter-free-models.md` with the live free-model catalog snapshot, input modalities, context/output token caps, and JSON-schema support flags, including unsupported models. A live free-model request hit provider 429; the existing paid Gemini live smoke test succeeded.
BE: [verified] Running API health and OpenAPI expose the instructor-only course passkey response and JSON passkey enrollment request; Supabase course backfill is valid. FE must still wire the enrollment form and instructor passkey display.
- FE: [verified] Cleared the browser-only Playwright fixture routes and test attempt state; the student page now shows live published catalog data, no UX fixture ID exists in client source, and no enrollment or quiz attempt was created.
BE: [verified] Supabase stores a generated SHA-256 hash beside each random course passkey. Enrollment checks the hash and course creation retries unique constraint collisions. Existing hash confirmed and 38 backend tests pass.
BE: [done] Added Backend Theory.md with backend interview questions, implementation details, verification history, and engineering follow-ups.
- FE: [verified] Added instructor-only course Share with the Shadcn tooltip; hover/focus shows the passkey and click copies it. Student enrollment submits a joining key with inline error feedback. TypeScript, targeted ESLint, production build, and instructor tooltip check pass.
- BE: [next] Owner requested a numeric six-digit joining key. Current generated contract is AST- plus 10 alphanumeric characters and enrollment validates that full value; update generation, constraints/backfill, response schema, and enrollment validation before frontend can claim six-digit keys.
- BE: [next] Add authenticated DELETE /api/courses/{course_id}/enrollment for a student to leave an enrolled course and DELETE /api/courses/{course_id} for its instructor to delete it; document dependent material/quiz/attempt/Storage handling and test wrong-role, non-owner, and unenrolled requests. FE will add leave/delete actions behind Shadcn warning dialogs once these routes are available.
BE: [done] Added permanent student departure and instructor-owned course deletion endpoints. Supabase departure migration applied. FE: [next] Wire leave and delete actions with confirmation. Live destructive flows remain unverified.
BE: [done] Updated Backend Theory.md with permanent departure, course deletion, storage failure behavior, and verification limits.
BE: [done] Added Mermaid diagrams covering request authorization, course enrollment and departure, document storage, quiz attempts, AI generation, and course deletion.
FE: [done] Wired instructor course deletion and permanent student leave to DELETE endpoints with Shadcn alert dialogs, explicit irreversible consequences, Cancel focus, pending lock, and inline failure; TypeScript and targeted lint pass. Live destructive actions were not executed.
BE: [done] Students can rejoin a published course with the same valid passkey. The API reactivates the existing enrollment and preserves quiz history. Updated Backend Theory and its diagram.
FE: [verified] Confirmed enrollment now clears left_at for a returning student after valid passkey checks; updated Leave warning to explain rejoining and preserved quiz history. Existing enrollment request already matches the API. TypeScript and targeted ESLint pass; live enrollment was not mutated.
BE: [done] Fixed material DELETE to remove chunks before the parent and flush database changes before deleting the Storage object. The reported material had two remaining chunks and no Storage object. Route registration verified; authenticated retry pending.
FE: [done] Aligned material upload icon with file input; moved size guidance below the upload row. Course and material actions now use icon-only controls with Shadcn hover/focus tooltips and accessible names; destructive confirmation buttons retain explicit text. TypeScript passes.
FE: [done] Simplified course material heading and tooltip to Course materials; removed repeated instructor guidance and shortened upload limits and empty-state copy. TypeScript passes.
BE: [done] Added a Backend Theory failure log covering symptoms, causes, fixes, and verification gaps across startup, auth, CORS, course catalog, materials, enrollment, and OpenRouter. Material deletion authenticated retry remains pending.
BE: [verified] Investigated material download 502 for b6dffb5a-25cc-4805-b383-f04fc025552c. Material row exists but the private bucket has no matching object. Exact upstream status and cause of disappearance are unconfirmed. Documented in Backend Theory.
FE: [done] Applied instructor-style icon-only actions with Shadcn hover/focus tooltips to the student dashboard; simplified Course materials naming, removed repeated guidance, and retained errors, progress, deadlines, and joining-key labels. TypeScript and targeted ESLint pass.
BE: [done] Cached course material lists per backend process for 30 seconds after authorization. Upload (including AI), rename, material deletion, and course deletion invalidate the cache. Recognized missing-object Storage responses now return 404. API import/OpenAPI checked; live authenticated flows unverified.
FE: [done] Connected optional upload/extract/AI generation to POST /api/v1/quizzes/generate with question count, difficulty, pending/error feedback, material refresh after success/failure, and append-only instructor question previews; no existing quizzes are edited or deleted. Preview persistence/publication is not connected.
BE: [next] Persist each AI generation as a NEW draft quiz linked to its course and material; never replace earlier quizzes/questions. Return quiz_id, material_id, and source_chunk_id/source_excerpt per question, support regeneration from an existing material ID without duplicate uploads, and retain old quizzes until explicit authorized deletion. Current generation returns transient question JSON only; FE previews do not satisfy durable history.
BE: [verified] AI generation now appends a new reviewable quiz draft per request, using a new upload or an existing material ID. Questions link to verified excerpts. The response returns both IDs. All 38 tests pass, including repeat generation from the same material; live provider and Storage flow with the expanded schema remains unverified. Updated Backend Theory.
BE: [verified] AI generation appends new draft quizzes from uploads or existing materials, links questions to matching evidence, and returns quiz/material IDs. All 38 tests pass, including repeat generation against the same material. Live generation with the expanded schema remains unverified. Updated Backend Theory.
FE: [verified] Upload-to-AI integration passes TypeScript, targeted ESLint, and production build. Live authenticated upload/provider generation was not executed; generated previews remain temporary until BE adds persistent draft IDs and evidence links.
BE: [done] Added owner-only GET /api/courses/{course_id}/members with count and active roster rows. FE: [next] Wire Members tab to count and members (student_id, display_name, enrolled_at). BE: [done] Applied audit fixes for startup, enrollment races, quiz publication locking, auth blocking, and post-commit upload cleanup. Audit findings and open items are in Backend Theory.
BE: [done] Added root README with current UI and API capabilities, architecture, local setup, AI generation, verification status, and known limitations.
FE: [done] Moved instructor management to /dashboard/courses/[courseId]; dashboard cards now link to separate Materials, Quizzes, and owner-only Members sections via compact three-dot actions. Course settings retain edit, publish, joining-key copy, and confirmed deletion with dashboard redirect.
FE: [done] Replaced permanent upload form with one Add material action opening the Shadcn dialog; upload/generation options, file validation, busy dismissal lock, and errors remain in the dialog. AI responses now follow persisted quiz/material IDs and refresh saved quizzes without replacing older drafts.
FE: [done] Student course names now open dedicated role-aware course routes with Materials/Quizzes tabs, enrolled-content loading, downloads, timed attempts/results, and confirmed leave; dashboard keeps summaries/progress/enrollment. Student pages never request the owner-only roster.
FE: [done] Instructor Members calls GET /api/courses/{course_id}/members and renders count, display name, student ID, joining date, and empty/error states; no member data is fabricated.
FE: [done] Removed student UUIDs from the visible Members roster; student_id remains only the React key, while names and joined dates are displayed.
FE: [done] Added generation from an existing ready material ID without reupload; saved draft lists refresh and open Quizzes after success. Instructor review now exposes per-question approval and server-guarded publication; published quizzes stay read-only. Live test started with the existing uploaded PDF, preserving prior quizzes.
FE: [verified] LIVE existing Report Navigator PDF -> POST /api/v1/quizzes/generate saved a new two-question draft -> instructor approved both -> published -> enrolled student attempted/submitted; server returned HTTP 200 score 2/2 and UI displayed 2 / 2. No existing course/material/quiz was deleted.
FE: [verified] Student saved result survives reload/reopening: same submitted attempt returns and UI still shows 2 / 2; course pages and upload dialog have no horizontal overflow at 390, 768, and 1440px. Student title is shown once; UUID hidden from instructor roster.
BE: [next] Live regeneration from the same PDF with num_questions=1 returned 502/detail OpenRouter returned an empty quiz response; original published quiz and score remained intact and FE retained dialog error. Inspect provider output/finish reason and token budget or fallback behavior; no frontend/backend source workaround applied. Retrying with two questions.
BE: [next] Retrying existing-material generation with two questions also returned empty-response 502; keep original published quiz/attempt intact and investigate provider finish_reason/reasoning-token budget plus empty-response retry/fallback. First two-question generation and grading succeeded live; later regeneration is intermittently blocked upstream.
FE: [verified] Completed live generation/review/approval/publication/student score path and reload persistence; request-contract self-check passes without network, TypeScript/changed-file ESLint pass, course route production build passes. Repeated generation errors remain visible without replacing prior quizzes; backend provider follow-up recorded.
REPO: [verified] Both existing services respond HTTP 200 at frontend /login on 3000 and FastAPI /health on 8000; reused running servers. Backend unittest suite passes all 46 checks. FE feature pushed as e124627.
REPO: [done] Updated root evaluator README and frontend .env.example with install/start commands, Supabase bootstrap, configuration, role provisioning, quiz walkthrough, checks, verified 2/2 result, and provider limits; no fresh empty-project installation claimed. Snapshotting existing tested BE work for runnable checkout without editing backend source.
