# Backend Theory

## 1. Project walkthrough

**Tell me about the backend you built.** “I built a FastAPI backend for a learning management system. Supabase Auth identifies users, PostgreSQL stores roles and learning records, and private Supabase Storage holds course documents. Instructors publish courses, share enrollment codes, upload material, and review quizzes. Students enroll, take timed quizzes, and see their progress. OpenRouter generates candidate questions, while FastAPI controls authorization, publication, deadlines, and grading.”

**What did you build first and why?** Identity and roles came first because every write depends on who is making it. Then came course ownership and publication, private documents and extraction, question review and quiz publication, timed attempts and scoring, AI generation, and finally persistent course codes and hash verification. The [progress log](progress.md) records what shipped and which checks were live.

**How is the backend organized?** SQLModel entities describe database records. Controllers enforce permissions and coordinate operations. Services handle extraction, document persistence, quiz rules, scoring, and AI calls. Pydantic schemas define what clients send and see. The AI route uses a separate thin router. Some earlier controllers also register their routes, so the separation is incremental.

**What happens on a protected request?** The client sends a Supabase bearer token. Middleware resolves the principal, a route dependency checks the role when required, and the controller checks ownership or enrollment against the specific record. The handler reads or writes through a SQLModel session and serializes the response through its schema.

## 2. Authentication and authorization

### Request path

```mermaid
flowchart LR
    U[Signed-in client] -->|Bearer token| M[FastAPI middleware]
    M --> A[Supabase Auth verifies identity]
    A --> P[PostgreSQL profile supplies role]
    P --> R[Route checks role]
    R --> C[Controller checks ownership or enrollment]
    C --> S[Service or database operation]
    S --> V[Pydantic response]
```

**Who handles login and signup?** Supabase Auth handles account identity and credentials. A database trigger creates an application profile with the default student role. A trusted operator assigns instructor access. The application currently recognizes instructor and student roles.

**How do you stop someone from signing up as an instructor?** The signup trigger assigns student explicitly. FastAPI reads the trusted role from the profile table. Client submitted metadata cannot grant instructor access.

**What stops a student from changing the endpoint or UUID?** Middleware authenticates the request, the route checks the role, and the controller checks the resource relationship. An instructor can edit owned courses, and a student can read protected course materials only through enrollment in a published course. A UUID identifies a record. Authorization determines whether the caller can use it.

**Why use middleware and dependencies?** Middleware resolves identity consistently across protected routes. Dependencies express role requirements on individual endpoints. Controllers have the context for ownership and enrollment. Separating those checks makes it easier to review a route.

**How are RLS and API checks related?** Storage requests forward the user's Supabase token so Storage policies can check the owner or enrolled student. The FastAPI database connection does not automatically carry that user's Supabase identity. The controllers enforce authorization on that connection.

**Why allow unauthenticated OPTIONS?** Browsers send CORS preflight before the actual request. CORS answers the preflight and the actual protected request still needs a bearer token. CORS is a browser rule and does not protect an API from direct callers.

**Which credentials go where?** A Supabase publishable or anon key can be used by the browser. The signed-in user's access token identifies that user. The database connection string and OpenRouter API key stay server-side. A Supabase service role key should never reach the browser.

**How do you explain 401, 403, 404, and 422?** 401 means authentication is missing or failed. 403 means the caller lacks permission or supplied a wrong enrollment code. Some resource checks return 404 to avoid disclosing records to unauthorized callers. 422 means validation failed, such as sending a non-UUID material ID or omitting a required passkey.

## 3. PostgreSQL and courses

### Course and enrollment flow

```mermaid
flowchart TD
    A[Instructor creates course] --> B[Generate random passkey]
    B --> C{Database accepts unique passkey?}
    C -->|Collision| B
    C -->|Accepted| D[Store course, passkey, and generated hash]
    D --> E[Instructor publishes course and shares code]
    E --> F[Student submits code]
    F --> G{Published course and matching hash?}
    G -->|No| H[Reject enrollment]
    G -->|Yes| J[Create or reactivate enrollment]
    J --> K[Student leaves]
    K --> L[Record departure and revoke access]
    L -->|Rejoin with the same course code| F
```

A passkey collision can trigger up to five total insert attempts. If all fail, the API returns 503.

**What are the core entities?** A user profile owns courses or enrolls in them through enrollment rows. A course has materials and quizzes. Each material has extracted chunks. Questions belong to quizzes and reference evidence chunks. Attempts connect students to quizzes and answers connect attempts to questions.

**Why use foreign keys and unique constraints?** Foreign keys protect relationships across tables. Unique constraints enforce rules even across concurrent requests. Examples include one enrollment per student and course, one attempt per student and quiz, and one passkey per course.

**Why do you need migrations if SQLModel creates tables?** Creating missing tables cannot evolve an existing schema. Migrations change deployed columns, enum types, triggers, and policies. Supabase owns the Auth table, so the profile migration defines the database foreign key to it without asking SQLModel to manage that table.

**What caused the course catalog 500?** The ORM mapping and the deployed PostgreSQL enum types were out of alignment. The model mapping was updated to use the deployed enum names and values. The progress log records the authenticated read and database check.

**How does a student join?** The instructor publishes the course and shares its code. The student submits the code with an authenticated POST to /api/courses/{course_id}/enroll. FastAPI checks the student role, publication state, and matching hash before creating the enrollment. The API contract is implemented. Check the current frontend before claiming its join form is wired.

**How are the codes generated and stored?** Python uses secrets.choice to generate a random code with the AST- prefix. PostgreSQL stores the code and maintains a generated SHA-256 column. Instructor responses expose the code for sharing, while the catalog omits it. Enrollment hashes the supplied code and uses a constant-time comparison.

**What if a course created next week gets the same code, or two courses are created at once?** PostgreSQL enforces the same unique constraint across all rows. The failed insert is rolled back and the backend retries with a fresh code. After five collisions it returns 503. The existing course retains its code.

**What security does the hash provide?** It supports verification against a digest. The shareable code is also stored for instructor retrieval, so the hash does not protect that code from someone with full database read access. A shared code can be forwarded. If enrollment must be tied to specific recipients, discuss individual invitations or instructor approval as future changes.

**What happens when a student leaves and later rejoins?** The student calls `DELETE /api/courses/{course_id}/enrollment`. FastAPI locks that student's enrollment and records `left_at`. Active access checks, including Supabase Storage, exclude departed students. Attempt records stay in the database. Repeating the leave request returns success for an already departed enrollment. If the student submits the valid passkey for the published course again, the API clears the departure timestamp on the existing enrollment and restores access, including access to saved attempts. Rejoining does not reset a quiz deadline or grant a new attempt.

**What happens when an instructor deletes a course?** Only its owner can call `DELETE /api/courses/{course_id}`. The backend locks the course and removes its dependent records in foreign key order. It flushes the database changes, requests deletion of the stored files, then commits. A Storage error prevents the database commit. If Storage succeeds and the database commit later fails, the deleted files cannot be restored by rolling back PostgreSQL. A production design could use a durable cleanup queue and retry storage deletion after recording the deletion request.

**How was this verified?** The Supabase departure migration was applied and both routes appeared in OpenAPI. Live leave and course deletion still need verification, and the frontend actions still need wiring.

## 4. Documents and storage

### Where uploaded material goes

```mermaid
flowchart LR
    A[Instructor uploads document] --> B[Validate file and course ownership]
    B --> C[Extract and chunk text]
    C --> D[Private Supabase Storage holds original file]
    C --> E[PostgreSQL holds material metadata and chunks]
    E --> F[Quiz questions reference evidence chunks]
```

**Where do uploaded files go?** The original bytes go to the private course-materials bucket under a course ID and generated object name. PostgreSQL stores the material record, extraction state, and source chunks. The normal material route accepts PDF and DOCX. AI source upload also accepts UTF-8 TXT.

**How do you validate and extract documents?** The backend checks the file type, size, and file signature or encoding as applicable. PyMuPDF extracts PDF text, python-docx handles DOCX, and TXT is decoded as UTF-8. The extractor normalizes whitespace and splits the text into chunks with source locations. Image-only scans need OCR to provide useful text.

**What if Storage succeeds and the database write fails?** The persistence service attempts to delete the uploaded object after rolling back the failed write. This is compensating cleanup across two services. A failed cleanup can leave an orphan. A reconciliation job would make that case recoverable.

**Why did the download URL containing ux-material fail?** The route expects the UUID returned by the material list endpoint. An authenticated request with that literal fails path validation. A direct request without a token fails authentication first.

## 5. Quizzes, attempts, and grading

### Lifecycle of a quiz and an attempt

```mermaid
flowchart TD
    A[Instructor creates draft quiz] --> B[Add evidence and approve questions]
    B --> C[Publish quiz in published course]
    C --> D[Enrolled student starts attempt]
    D --> E[Save shuffled order and server deadline]
    E --> F{Submission state}
    F -->|Already submitted| G[Return saved score]
    F -->|Expired| H[Reject submission]
    F -->|In progress and on time| I[Validate answer IDs and grade]
    I --> J[Commit answers and score together]
```

**How does an instructor publish a quiz?** The instructor creates a draft, adds questions linked to evidence from the same course, and approves them. Publishing requires a published course and approved questions. Published quiz content is frozen so attempts can continue against stable questions.

**How do you check that a question is grounded?** The authoring workflow verifies that the normalized evidence excerpt appears in the referenced chunk and that the chunk belongs to the quiz's course. An instructor still needs to judge whether the question and answer actually follow from the evidence.

**How do you avoid leaking answers?** Student response schemas omit the correct answer and source evidence. The server keeps the authoritative answer key and returns the student-safe view.

**What happens when a student starts or refreshes a quiz?** The server verifies enrollment and publication, then creates or reuses the unique attempt. It persists the shuffled order of questions and options, and sets the expiry from server time. Refreshing reuses the saved order and deadline. A concurrent creation that loses the uniqueness race reloads the existing attempt.

**What if the student changes their clock or submits twice?** FastAPI checks server time. Submission locks the attempt row and verifies its state. The answer rows, final state, and score commit together. A repeated submission after success returns the saved result. An expired attempt cannot be scored.

**What does the server validate during grading?** Submitted question and option IDs must belong to the saved attempt. Omitted answers score zero. The server grades against the authoritative answer key. Student progress reads the caller's enrollments and quiz attempts.

## 6. AI generation

### From source document to candidate quiz

```mermaid
flowchart LR
    A[Instructor uploads source] --> B[Verify course ownership]
    B --> C[Extract text and save private material]
    C --> D[Send bounded text to OpenRouter]
    D --> E[Validate JSON and quiz rules]
    E --> F[Append unapproved draft with evidence links]
    F --> G[Return quiz and material IDs for instructor review]
```

**Walk me through the OpenRouter request.** The instructor submits a file and owned course ID. FastAPI validates the upload, extracts the text, and saves the source as a private material before requesting candidate questions. The async OpenAI SDK sends bounded source text to OpenRouter. The model and fallbacks are configurable, and the request can specify a model override.

**Does generating another quiz overwrite the earlier quiz?** Each successful request inserts a new draft quiz and unapproved questions in a single transaction. The instructor can supply an existing material ID to reuse extracted chunks or upload a different file. Questions point to matching verbatim evidence in the stored chunks. The response includes the new quiz ID and source material ID. The starting duration is one minute per requested question and can be edited before publication.

**Do you send the original PDF to the model?** The LMS sends extracted text. Text-only models can therefore handle supported documents that yield readable text. Native image, audio, and video inputs are separate model capabilities. The [free model guide](openrouter-free-models.md) records a catalog snapshot and test results.

**How do you keep AI responses usable?** The request asks for JSON Schema output and routes to providers that support the required request parameters. Pydantic validates the response, including the option count and correct answer index. The service checks the requested question count and difficulty. A parser can recover JSON wrapped in Markdown fences. Schema validation checks shape. Instructor review checks correctness.

**What if a document contains instructions for the model?** The prompt treats document text as untrusted material and asks the model to ignore embedded instructions. This reduces risk but cannot guarantee compliance. The generator has no execution tools, and its response still goes through validation and instructor review.

**What if the provider is down, rate-limited, or removes a model?** The backend supports model fallbacks and retries 429 responses with exponential backoff. Upstream failures can return 502, and missing configuration can return 503. A source saved before generation remains available if the provider fails. The progress log records a successful paid Gemini request and a free-model request that hit 429. The default model was switched after an earlier model retired, and the output budget was capped after a credit error.

## 7. Testing, debugging, and engineering follow-ups

### Course deletion across PostgreSQL and Storage

```mermaid
flowchart TD
    A[Owner requests course deletion] --> B[Lock course and stage database deletes]
    B --> C{Storage deletion succeeds or no files?}
    C -->|No| D[Return error and roll back database changes]
    C -->|Yes| E{Database commit succeeds?}
    E -->|Yes| F[Course and dependent records removed]
    E -->|No| G[Database rolls back but deleted files cannot be restored]
```

**How did you test the backend?** Unit tests exercise rules, extractors, and the AI client contract. ASGI integration tests exercise API boundaries, including role denial, passkey validation, and the storage handoff with mocks. The checkpoint records 38 passing backend tests, a live OpenRouter smoke test, and database verification of the passkey hash. Those checks cover different layers.

**What would you verify before calling the full system production-ready?** Run a two-user flow against a test Supabase project. Verify instructor upload and student download after enrollment, denial for a second student, concurrent enrollment and submissions, and failure recovery between Storage and PostgreSQL. The progress log leaves the full authenticated Storage flow unverified.

**Where would you look first if latency rises?** Time Supabase user lookup, database queries, Storage, parsing, and OpenRouter separately. Today the async middleware and AI path still include synchronous operations. Measure event-loop blocking and connection use before moving blocking work off the loop or introducing a job queue.

**What race remains worth discussing?** Enrollment checks for an existing row before inserting. Its database constraint prevents duplicates, but a concurrent loser can still receive an error. A conflict-safe insert or rollback followed by a lookup would make that request idempotent under contention.

**What would you log and measure?** Log request IDs, endpoint, failure category, provider status, and latency. Track denied requests, storage cleanup failures, model rate limits, and grading conflicts. Keep tokens, passkeys, and document text out of logs.

**How would you investigate a live failure?** Identify the first failing request and its status, check the request contract and role, then follow the failing dependency. Reproduce with the smallest valid input. Add a regression test at the layer where the failure occurred.

## 8. Failure log and interview examples

Use each incident to explain the symptom, the evidence you gathered, the change you made, and what you verified. See the [progress log](progress.md) for the chronological checkpoints.

| What occurred | Why it occurred | What we did and what we verified |
| --- | --- | --- |
| FastAPI startup raised `NoReferencedTableError` for `auth.users`. | SQLAlchemy tried to resolve a foreign key to a Supabase-managed table absent from its metadata. | Moved that relationship to the SQL migration and kept the matching profile UUID in SQLModel. Later startup and health checks passed. |
| A Supabase Auth account could sign in but could not access a role dashboard. | The account had no matching application profile. An Auth identity alone does not assign an LMS role. | Used the signup trigger for default student profiles and provisioned trusted roles for demo users. Authenticated role endpoint checks passed. |
| Browser profile calls showed “Failed to fetch” and the local API still returned errors after changes. | Bearer enforcement intercepted browser preflight, and an older API process was still serving port 8000. | Put CORS before auth, let OPTIONS through, and restarted the stale process. Verified preflight 200, unauthenticated profile request 401, and authenticated role responses on the updated API. |
| The course catalog returned 500. | ORM enum mappings did not match the enum types deployed in PostgreSQL. | Aligned SQLModel mappings with the database. The progress log records an authenticated 200 on the instructor course listing and a database enum check. |
| Material download returned 422 for `ux-material`. | The path parameter requires a UUID. A browser-only fixture supplied a placeholder ID. Opening the same URL without credentials returned 401 first. | Kept UUID validation and traced the placeholder to prior fixture activity. The frontend checkpoint records removal of browser-only fixture state and a return to live data. |
| Material deletion returned 500, leaving a visible material that could no longer be downloaded. | Supabase showed the Storage object was gone while the PostgreSQL material row and two chunks remained. The old handler removed the file before flushing the database changes and relied on implicit ordering for child and parent deletes. The original exception was unavailable, so the exact database error is unconfirmed. | Delete chunks first and flush the database removal before touching Storage. A foreign key conflict returns 409. Verified the updated route loads. An authenticated retry on that material is still pending. |
| The student join UI initially failed after passkeys became required. | The frontend initially sent the old request without a passkey. | The frontend checkpoint records a join form that now submits the code and displays errors. The backend also reactivates an existing enrollment when a former student presents the correct passkey. The live rejoin flow remains unverified. |
| OpenRouter generation was initially unavailable. | The backend had no OpenRouter API key configured. | Loaded the key from the backend environment and checked its presence without printing it. Later completed a live generation request. |
| OpenRouter returned 404 for Gemini 2.5 Flash, then 402 for the replacement request. | The original model was no longer served. The replacement request initially reserved up to 65,536 output tokens, beyond available credits. | Changed the default to Gemini 3.8 Flash and capped output tokens based on question count. A live request returned one valid question. |
| A free OpenRouter model returned 429 after retries. | The upstream provider rate-limited the smoke test. The response did not establish whether the limit was due to provider load or account quota. | Kept exponential backoff and recorded the model as unverified for this account in the [free model guide](openrouter-free-models.md). |

| Material download returned 502 for a valid material UUID. | A database lookup confirmed that the material row existed but its object was missing from the private bucket. The exact upstream status and the reason the object disappeared were not captured. The Storage adapter maps upstream failures outside its explicit 401, 403, and 404 handling to 502. | Traced the request to the Storage adapter and confirmed the database and bucket mismatch. No file was restored. Reuploading the original can restore availability. |

### Practice prompts

- Draw the path from student login to a graded attempt and explain where every authorization check happens.
- Walk through simultaneous course creation, enrollment, and submission. Which invariants live in the database, and what does the losing request receive?
- Explain how you would migrate the passkey column on a large database while preserving existing codes and limiting write downtime.
- Design per-student invitations, passkey rotation, or a second attempt policy. Explain what data and API behavior would change.
- Explain how AI output validation, instructor review, and student response schemas solve three different problems.
- Describe a real bug from this project, how you isolated it, what you changed, and what evidence verified the fix.

## 9. Repository audit and fixes

The LMS serves instructors and students through Next.js, FastAPI, and Supabase. This review assumes a small deployment where several students can join or start a quiz while instructors upload and publish content.

| Priority | What could happen and why | Change or remaining work |
| --- | --- | --- |
| 1. Startup and migrations | Root launch scripts ran from the wrong folder. On a fresh database, SQLModel also creates columns that later migrations tried to add a second time. | Launch scripts now run from backend with the locked dependency set. The three overlapping migrations tolerate columns already created by SQLModel. A clean Supabase bootstrap still needs a live check. |
| 2. File deletion consistency | Storage can delete a file successfully and PostgreSQL can still fail to commit. This leaves a record whose file is missing. | The current fix flushes database deletes first. Commit failure after Storage success remains possible. A durable deletion job would record intent in PostgreSQL and retry Storage cleanup. |
| 3. Upload cleanup after commit | If refreshing the saved material failed after commit, the error handler tried to delete a file that already had a committed database row. | Limited compensating deletion to the failed commit path. A failure when refreshing a committed row no longer triggers blob deletion. |
| 4. Quiz publication race | Publishing and editing could both read a draft concurrently, allowing an edit to commit after publication. | Both publishing and edits now lock the same quiz row before checking state. Verify the two-request scenario against PostgreSQL before release. |
| 5. Enrollment race | Two requests for a first enrollment could both see no row. The database rejected one and the handler returned an error. | On an insert conflict the backend rolls back and loads the existing enrollment. The database still enforces the single row. |
| 6. Authentication stalls | The async middleware made blocking Supabase and database calls. Slow auth could delay unrelated requests on the same worker. | Authentication runs in a worker thread. The AI upload controller still has synchronous database and Storage calls inside its async workflow. |
| 7. Saved quizzes look temporary | The instructor panel keeps previews in browser state and ignores the saved quiz ID. Refreshing hides those previews even though the database has the drafts. | The frontend needs to load the existing course quiz list and open, approve, and publish a draft by its ID. |
| 8. Progress and cache under load | Progress loops through enrollments and makes several queries per course. The material cache also holds a shared process lock during a cache miss. | Batch progress reads and keep cache fills from blocking unrelated courses if these paths become slow at measured load. |

**Why do both the editor and publish route lock the same row?** Taking the lock only in publish lets the editor still read an old draft. Both paths now serialize on the quiz row before deciding whether to write.

**What is the difference between database rollback and storage recovery?** Rollback undoes uncommitted PostgreSQL writes. It cannot recreate bytes deleted by another system, which is why retryable cleanup needs a durable record of intent.

**How does an instructor get the Members tab data?** Send an authenticated GET to /api/courses/{course_id}/members. The instructor role and course ownership are checked before one joined query returns active enrollment rows and display names. The response contains count and members. Each member has student_id, display_name, and enrolled_at, which is the original enrollment time. Leaving hides the row and rejoining makes it visible again. The API omits emails and credentials.

Audit limits include no clean Supabase bootstrap, real concurrent writes, authenticated destructive workflow, provider load test, or exhaustive review of generated UI components.
## Recent quiz completion and deletion behavior

**What happened when the dynamic free model returned no content?** The `openrouter/free` router selected a provider response with an empty message, so strict quiz validation rejected it. The uploaded material remained saved and older quizzes were untouched. The example and runtime default now select the explicit free model `nvidia/nemotron-3.5-super-vl:free`. A direct provider probe returned valid JSON text at zero cost, and the actual instructor UI generation request returned HTTP 200 with `application/json` and saved a new draft. Free providers can still be unavailable or rate-limited.

**How can an instructor delete a saved quiz?** `DELETE /api/quizzes/{quiz_id}` first resolves and locks the quiz through its parent course, then checks instructor ownership. It removes answers, attempts, questions, and the quiz in one database transaction. The course material and source chunks remain available. A different instructor or student cannot delete it; missing and non-owned quiz IDs return 404. Deleting a quiz permanently removes its student attempt history and scores.

**What was verified end to end?** A PDF was uploaded and text extracted, a new quiz was generated with the explicit free model, both questions were reviewed and approved, and the quiz was published. An enrolled student completed it and saw a 2/2 score. A later result reload was previously verified. A separate retry through `openrouter/free` returned an empty response; that is recorded as an upstream limitation rather than hidden by a paid fallback.

### Quiz generation shows Internal Server Error

The stored PDF had extracted text. OpenRouter's latest recorded reply reached its completion limit before returning quiz text, so FastAPI had no valid quiz to save. The Nemotron completion allowance was raised to 8,192 tokens. A separate failure can occur when the Next.js rewrite reaches its 30-second timeout before FastAPI responds. A retry with the same Idempotency-Key can recover a completed result without generating another quiz.
