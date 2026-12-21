# Repository Guidelines

## Project Structure

`backend/app/` contains the FastAPI API, SQLModel entities, authentication, and configuration. `client/app/` contains Next.js routes, layouts, and global styles. Static frontend assets belong in `client/public/`. Assignment requirements and architecture live in `docs/`. Read `client/AGENTS.md` before frontend changes and consult the installed Next.js documentation it specifies.

## Strict MVC Architecture

Apply MVC to all backend and frontend features. The current scaffold requires incremental alignment with these boundaries.

- **Backend models** belong in `backend/app/models/` and define persistent entities and domain data. **Controllers** belong in `backend/app/controllers/`, validate requests, enforce authorization, and delegate operations. Register them through thin FastAPI routers. **Views** are explicit response schemas and serialized API responses. Keep workflows in services and persistence operations in repositories when needed.
- **Frontend models** belong in `client/models/` and define domain types and data access contracts. **Controllers** belong in `client/controllers/` as hooks or modules handling requests, state transitions, and user actions. **Views** belong in `client/views/` and render controller data with explicit props and callbacks. Keep `client/app/` pages as thin route composition layers.
- Views must not contain business rules or direct database/provider calls. Models must not import views or controllers. Keep scoring, deadlines, permissions, and AI validation authoritative in FastAPI.

## Development Commands

- Frontend, from `client/`: `pnpm install`, then `pnpm dev`.
- Frontend checks: `pnpm lint` runs ESLint; `pnpm build` produces the production build.
- Backend, from `backend/`: `uv sync`, then `uv run uvicorn app.main:app --reload`.
- API documentation: `http://127.0.0.1:8000/docs`.

## Clean Code and Naming

Use DRY to consolidate repeated rules and KISS to keep solutions straightforward. Apply single responsibility and avoid speculative abstractions. Prefer descriptive names, small cohesive functions, explicit interfaces, and actionable errors. Use four-space Python indentation, two-space TypeScript indentation, Python `snake_case`, React `PascalCase` components, and TypeScript `camelCase` functions. Follow existing ESLint configuration and surrounding formatting.

## Testing and Reviews

No test suite or coverage target is currently configured. Document manual verification and relevant lint/build results. Future tests should cover authorization, grading, expiry, and invalid inputs. Use `test_*.py` for backend tests and `*.test.ts(x)` for frontend tests once tooling is selected.

Use descriptive imperative commit subjects and include a commit body that summarizes the changes and relevant verification. Keep commits in the AST root repository. PRs should explain behavior, verification, limitations, and linked issues when applicable; attach screenshots for UI changes.

## Security and Configuration

Keep secrets in ignored environment files. Never expose Supabase service credentials to browsers. Authorize private materials and validate submissions server-side. Confirm additional technology choices with the owner before integration.

## Progress Checkpoints

After each completed step, append one concise, informational checkpoint to `docs/progress.md`. Prefix frontend work with `FE:`, backend work with `BE:`, and repository-wide or shared work with `REPO:`. Include the result, verification, blocker, or next action needed for another agent to continue. Use `[done]`, `[verified]`, `[blocked]`, or `[next]`; preserve existing entries.
