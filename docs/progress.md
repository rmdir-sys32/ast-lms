# Backend progress

- Stack: Supabase Auth + PostgreSQL + private Supabase Storage. PDF/DOCX scope; legacy DOC excluded. AI provider remains open.
- Pinned dependencies and refreshed `uv.lock`; backend currently has Supabase token verification, `user_profiles` roles, eight LMS entities, `/health`, `/api/me`, and role-guarded `/api/instructor/dashboard`.
- User's latest direction: implement all required roles/endpoints using MVC architecture.
- Existing code is not yet MVC and does not yet implement course/material/quiz/attempt/progress workflows. Auth users and role profiles need Supabase project setup; no project credentials are in this workspace.
- Next pickup: split into models, services, controllers/routers; implement role-protected CRUD and publication, private material upload/download + PDF/DOCX extraction, student catalog/enrollment, quiz review/approval, timed attempts/scoring/progress. Add Supabase SQL policies/demo role provisioning instructions and API acceptance checks.

## Login and signup navigation fix

Verified on 2026-12-21 with Next.js 16.5.3 and the running local development server.

### Changes

- Added `export const instant = false` to the Server Component pages for `/login` and `/signup`, following the installed Next.js guidance for opting individual segments out of instant-navigation validation.
- Kept route files thin and moved page presentation into `client/views/login-view.tsx` and `client/views/signup-view.tsx`.
- Shared the authentication page shell through `client/views/auth-layout.tsx`.
- Connected Sign up to `/signup` and Sign in to `/login` using Next.js links.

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

- Added the supplied project URL and publishable key to ignored `client/.env.local`, with placeholders in the tracked `client/.env.example`.
- Added browser and server clients in `client/utils/supabase/` and shared environment validation.
- Added `client/proxy.ts`, the Next.js 16 request handler convention, to invoke session refresh using `auth.getClaims()`. The helper updates request and response cookies and forwards SSR cache protection headers.
- The package installation was run at the repository root. Updated Turbopack's root to include those dependencies and documented installation in `client/README.md`. Root dependencies remain in the root package manifest and lockfile.
- Added a root ignore rule for `node_modules`.
- Verified TypeScript and targeted ESLint checks. Loaded `/login` and `/signup` in a browser after the configuration change; both rendered with zero console errors or warnings. Confirmed `.env.local` is ignored by Git.
- Session refresh with an actual expired session, database access, and login/signup submissions remain unverified. This setup supplies auth infrastructure; the forms still need authentication controllers and submission handlers.


## Authentication UI defaults

- Replaced Acme branding with AST LMS. Login is prefilled with the requested public demo values `admin` / `admin`. These values do not represent a provisioned Supabase account.
- Removed Apple sign-in and disabled Google sign-in on both forms using a shared button. Google OAuth needs provider credentials and redirect configuration in Supabase and Google Cloud.
- Added descriptive form placeholders and autocomplete attributes. Signup credentials remain empty because no new account email was provided.
- Added a shared form controller that prevents default submission and displays the pending authentication status, keeping entered credentials out of URL query strings.
- Browser checks confirmed AST LMS branding, no Apple button, a disabled Google button on both routes, login defaults, and submission feedback without URL changes. Targeted ESLint checks passed.

## Authentication checkpoints

- [done] Updated login defaults to admin@gmail.com / admin, restored email input validation, and preserved AST LMS branding with Google disabled on both forms.
- [done] Connected the authentication model to Supabase signInWithPassword/signUp and the controller to pending state, duplicate-submission prevention, password confirmation checks, provider errors, and success feedback; verification pending.
- [decision] Log every completed step as a single-line checkpoint in docs/progress.md for agent handoff; live account provisioning and Google OAuth configuration remain external dependencies.
- [verified] TypeScript and targeted ESLint passed for the connected auth forms, controller, and model.
- [verified] Browser login defaults are admin@gmail.com / admin; Google is disabled; live Supabase password login returned Invalid login credentials, restored the submit button, and left the URL query empty.
- [blocked] The supplied account credentials are not accepted by Supabase; create/reset the account in Supabase Authentication before expecting login success. No account or role was provisioned by this change.
- [verified] Signup renders and rejects mismatched passwords locally with Passwords do not match; Google stays disabled and no credentials enter the URL. Actual signup and successful authenticated-session refresh remain unverified.
- [next] In Supabase Authentication > Users, create/reset admin@gmail.com with a password accepted by the project's policy; then retry login. Configure role separately in user_profiles. Google OAuth remains disabled pending provider setup.
- [done] Updated client setup documentation for connected auth and added the checkpoint convention to root AGENTS.md so subsequent agents follow the same progress log.
- [done] Backend startup fix: removed SQLModel FK resolution to Supabase-managed auth.users and stored role/status enums as strings; configured .env now loads, and create_all completed against the configured PostgreSQL project. Signup migration and live role authorization still pending.
- [verified] Retried Supabase login for admin@gmail.com with the corrected password admin123; Supabase returned Invalid login credentials, so the account/password pair still does not match the configured project.
- [next] In Supabase Authentication > Users, confirm admin@gmail.com exists in this project and reset its password to admin123, then retry /login.
- [verified] Supabase login now accepts admin@gmail.com / admin123; browser reports Signed in successfully and stays on /login. Authentication works; post-login dashboard navigation is not yet implemented.
- [verified] Supabase query found admin@gmail.com in Auth, but no matching public.user_profiles row and no auth metadata role; app RBAC cannot resolve the account until a trusted instructor/student profile is provisioned.
- [done] Removed email/password defaults from login; existing account password is admin123 per user update.
- [blocked] No Supabase MCP or service-role key is available in this session; cannot assign the Supabase auth user an instructor/student role directly. Logged-in admin currently has no user_profiles record per prior database lookup.
- [verified] Supabase MCP migration confirmed role enum {instructor, student}; installed auth signup trigger to assign student profiles and provisioned the existing admin@gmail.com account as instructor. Verified profile role and trigger.
- [done] Removed all email/password prefill from login and signup; login uses the current password admin123 per user instruction.
- [done] Login now redirects to /dashboard after Supabase sign-in; confirmed in browser with admin@gmail.com / admin123.
- [done] Added role-aware /dashboard for instructor/student panels, sign-out, and explicit missing-role setup feedback; client reads role from authenticated FastAPI /api/me.
- [verified] TypeScript and targeted ESLint pass; authenticated browser reaches /dashboard. Account currently has no user_profiles row, so admin/student panel cannot resolve until instructor role is inserted for its auth UUID.
- [blocked] Supabase MCP is unavailable and backend credentials contain no service-role key; cannot safely provision the missing instructor role from this environment. Run SQL in Supabase SQL Editor: insert into public.user_profiles (id, role, display_name) select id, 'instructor', 'Admin' from auth.users where email = 'admin@gmail.com' on conflict (id) do update set role = excluded.role, display_name = excluded.display_name; then refresh /dashboard.
- [done] Redesigned shared login/signup shell to client/docs/design.md: split blue/white layout, AST LMS mark, Inter hierarchy, 8px spacing basis, 15px controls/card, subdued orbital geometry.
- [verified] Browser-loaded /login and /signup with brand, form, and disabled Google state visible; Apple absent and no browser console errors. TypeScript and targeted ESLint passed.
- [next] Auth endpoints and backend role provisioning remain as previously recorded; this visual redesign did not change auth behavior.
- [verified] Auto Login clicked in browser and authenticated the demo admin, redirecting to /dashboard; TypeScript and targeted ESLint pass.
- [blocked] Dashboard did not render Instructor panel during the 12-second check; inspect browser snapshot/status for backend /api/me response and resolve before claiming role panel works.
- [verified] Backend API started successfully on port 8000 and /health returned ok; existing Next.js dev server is already running on port 3000. Supabase admin profile is instructor and new signups default to student. Next checklist work: course creation/publication, then private PDF/DOCX upload/extraction.
- [done] Changed demo login shortcuts to instructor@astconsulting.in and student@astconsulting.in; both use current demo password admin123 and enter the shared role-aware dashboard.
- [done] Added role-guarded FastAPI GET /api/student/dashboard to pair with the existing instructor dashboard endpoint.
- [next] Verify both Supabase users exist, their passwords match, and profile roles are instructor/student; check user clarification for “Mario run” before any Supabase migration action.
- [done] Role dashboard now requests /api/instructor/dashboard or /api/student/dashboard after resolving /api/me, so panel access uses FastAPI role guards.
- [verified] TypeScript and targeted ESLint pass after adding role endpoint routing.
- [blocked] Instructor Auto Login for instructor@astconsulting.in did not authenticate in browser; inspect /login status. Role account provisioning and password validation remain needed before panel verification.
- [verified] Corrected the demo role profiles through Supabase MCP: instructor@astconsulting.in=instructor; student@astconsulting.in=student. Auth users exist. Password validity still requires interactive sign-in; next checklist item remains instructor course create/publish, then material upload/extraction.
- [done] Created instructor@astconsulting.in and student@astconsulting.in through Supabase Auth signup using demo password admin123, then upserted public.user_profiles with instructor/student roles and created_at; verified both role rows.
- [done] Supabase Auth accounts exist for instructor@astconsulting.in and student@astconsulting.in; role rows verified, password admin123, and email confirmation enabled for both demo users.
- [verified] API responds at 127.0.0.1:8000/health; browser dashboard still reports Failed to fetch when calling profile API, investigate CORS/network before claiming role dashboards work.
- [next] User explicitly requested initial GitHub push to git@github.com:rmdir-sys32/ast-lms.git; repository had no commits/remotes. Root ignore rules exclude backend/client env files and dependencies.
- [verified] Initial commit preparation is staged only in the AST root repository; local .env files and pnpm runtime cache are excluded before commit.
- [done] Root AST commit created with project source and lockfiles; no inner client/backend repository commits were made.
- [done] Expanded AST-root .gitignore for local env secrets, dependency trees, virtualenvs, caches, build output, logs, and browser artifacts while retaining .env.example files.
- [blocked] AST-root commit ce50f36 is on main and origin is git@github.com:rmdir-sys32/ast-lms.git; push was rejected because SSH authenticated as m-tabish without repository access. Add m-tabish as a collaborator or configure an authorized SSH identity, then run git -C E:\CODE\ast push -u origin main.
- [verified] Switched AST root origin to github-rmdir identity, verified SSH as rmdir-sys32, and pushed main successfully; local main tracks origin/main.
- [done] Updated root AGENTS.md to require a descriptive commit body alongside the subject; pushed commit f57c657 with a body via the RMDIR identity from AST root.
- [done] Added FastAPI authentication middleware for all /api/* routes: require Bearer token, verify it with Supabase Auth, resolve principal and role from PostgreSQL; route dependencies still enforce instructor/student role. [verified] unauthenticated /api/me returns 401 and app imports cleanly. Resource-level ownership/enrollment checks remain required as routes are added.
- [done] Added checkpoint area prefixes to AGENTS.md: FE for frontend, BE for backend, REPO for shared/repository work.
