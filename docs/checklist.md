# LMS implementation checklist

Start by getting Next.js and FastAPI running locally and proving that FastAPI denies a student access to an instructor route. Then build one complete flow from instructor upload and quiz publication to student enrollment, submission, and progress. Aim to finish that flow by hour 18 and use the remaining six hours to verify it and prepare the submission.

Based on the [architecture](architecture.md) and [assignment](assignment.md). Use current stable releases during setup and pin the versions selected. Support PDF and DOCX. The assignment and architecture also list legacy `.doc`, which is excluded by the latest scope direction. Record that gap in the submission so the reviewer can see it.

## 1. Scope and stack

- [ ] Keep the 24-hour MVP to one working instructor-to-student flow. Use multiple choice with one correct option, one scored attempt per student per quiz, and progress based on submitted quizzes out of published quizzes.
- [ ] Confirm persistence, private file storage, PDF/DOCX extraction, the AI provider, and sessions before adding their dependencies. Check current stable releases and compatibility when selecting them.

## 2. System layout

- [ ] Scaffold `frontend/` and `backend/` in the same repository. Next.js owns the UI. FastAPI owns authorization, private file access, publication, generation, grading, and deadlines.
- [ ] Keep persistence, storage, extraction, and AI calls behind the backend. Document local startup and put environment variable names with placeholder values in `.env.example`.

## 3. Data model and state

- [ ] Define `User`, `Course`, `Material`, `Enrollment`, `Quiz`, `Question`, `Attempt`, and `Answer`, along with the API payloads the UI needs. Seed one instructor and two students.
- [ ] Enforce ownership, one enrollment per student and course, one attempt per student and quiz, and one answer per attempt and question. Store material extraction status and source references, question approval, and the saved attempt order, deadline, and result.
- [ ] Allow courses to publish independently. Publish a quiz only in a published course with at least one question and every question approved. Editing a draft question clears approval. Published quizzes stay fixed. Enrollment unlocks materials, published quizzes, and the student's own results.

## 4. Project sections and build order

| Time | Step | Done when |
| --- | --- | --- |
| 0–2 h | App setup and roles | Both apps run locally, demo accounts reach the right panel, and FastAPI denies a student request to an instructor route. |
| 2–5 h | Courses and materials | An instructor can create and publish a course. A sample PDF and DOCX each produce usable text. Unreadable and unsupported files show clear errors, and stored files have no public URL. |
| 5–9 h | AI generation and review | An instructor can generate a draft from one selected material, inspect its evidence, edit and approve questions, and publish the quiz. |
| 9–12 h | Student course flow | A student can browse published course summaries, enroll, and open materials and published quizzes. An unenrolled student is denied material access. |
| 12–18 h | Timed attempts and progress | A student can finish a timed quiz and see the score and progress. Refresh preserves the order and deadline, and late or invalid submissions cannot change the score. |
| 18–21 h | Acceptance pass | Run the checks in section 7 and fix failures that affect required behavior or the demo. |
| 21–24 h | Submission | A fresh checkout runs using the README, the demo evidence shows the full flow, and the GitHub repository link is ready. |

## 5. AI generation, review, and file security

- [ ] Enable and verify Supabase RLS policies for every table or Storage bucket accessed directly by the browser. Keep FastAPI role, ownership, and enrollment checks authoritative for backend routes; direct PostgreSQL connections do not inherit a browser user's RLS context.
- [ ] Limit upload size, allow only the course owner to upload, and validate the PDF or DOCX extension and file signature. Use generated storage keys and check ownership or enrollment on every download. Surface extraction errors and empty text clearly.
- [ ] Give text chunks stable IDs and source locations. Send a bounded set of chunks from the selected material as untrusted source text. Tell the model to ignore document instructions and omit questions without evidence. Give it no tools or secret access.
- [ ] Validate each draft against the response schema, four distinct options, one valid correct option ID, an ID from the supplied chunks, and an excerpt that matches the source after normalization. Reject invalid items and show a clear failure if none remain.
- [ ] Show each excerpt and its location as plain text. Require the instructor to check that it supports the answer before approval. Keep AI keys on the server and keep secrets, uploads, and extracted text out of Git and request logs.

## 6. Assessment contract

- [ ] On start, require enrollment and a published quiz. Create or reopen one attempt, with the same saved question and option order and server deadline on every load. Omit answer keys and source excerpts from the student attempt payload.
- [ ] Drive the countdown from the server deadline. Use server time to reject submissions at or after expiry and show the attempt as expired.
- [ ] On submit, validate ownership, status, deadline, and question and option IDs against the saved attempt. Reject duplicate question IDs and count unanswered questions as incorrect. Save answers and the score atomically and return the saved result for repeated successful submissions.
- [ ] Show score and total questions. Show submitted quizzes divided by published quizzes, with an empty state when there are no published quizzes. Exclude expired attempts from completed progress.

## 7. Requirement coverage and demo checks

- [ ] With browser credentials, verify RLS denies cross-user profile/course/material access and unauthorized Storage operations; confirm backend endpoints also deny wrong roles, non-owners, and unenrolled students.
- [ ] Confirm a draft course is absent from the catalog and appears after publication. Confirm an unapproved quiz cannot publish, editing clears approval, and approving again allows publication.
- [ ] Upload one readable PDF and DOCX and one unreadable file. Trace each retained generated question to its source. Use a sample document containing unrelated instructions to check that the draft stays on topic and unsupported output is rejected.
- [ ] Enroll one student and download a material. Confirm a second, unenrolled student is denied direct access and AI keys are absent from browser responses.
- [ ] Start the same quiz as two enrolled students. Check that both question and option orders are shuffled and persisted, allowing for coincidental matches. Refresh one attempt and confirm the order and deadline stay the same.
- [ ] Try a late submission, another student's attempt, and an option from the wrong question. Submit known answers, verify the expected score and progress, then retry and confirm the saved result is returned.

## 8. Submission checklist and limits

- [ ] Prepare the working GitHub repository link and include the architecture diagram. Verify setup from a fresh checkout using the README.
- [ ] Document the overview, features, stack, architecture, setup, environment variable names, AI integration and guardrails, decisions, assumptions, limitations, and future improvements.
- [ ] Capture screenshots or a short walkthrough of upload, evidence review, publication, enrollment, quiz submission, and results.
- [ ] Document the PDF/DOCX scope, the readable text requirement, and deferred OCR, self-service signup, multiple scored attempts, and richer analytics.
