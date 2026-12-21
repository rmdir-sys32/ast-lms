# AI-powered LMS and assessment platform

## 1. Scope and stack

Build one working flow within 24 hours. An instructor uploads course material, generates and reviews a quiz, and publishes the course and quiz. A student enrolls, accesses the material, takes the timed quiz, and sees a score and course progress.


| Area | Decision |
| --- | --- |
| Frontend | Next.js for the instructor and student panels |
| Backend | FastAPI for authentication, authorization, course and quiz rules, document processing, AI calls, and scoring |
| Persistence, file storage, document extraction, AI provider, and session implementation | Open choices. Confirm before installing or integrating additional technologies. Their responsibilities and acceptance criteria are defined below. |
| MVP defaults | Multiple choice with one correct option, one scored attempt per student per quiz, and progress measured by completed quizzes out of published quizzes |

## 2. System layout

```mermaid
flowchart LR
    I[Instructor] --> UI[Next.js]
    S[Student] --> UI
    UI --> API[FastAPI]
    API --> DATA[(Application data)]
    API --> FILES[(Private course files)]
    API --> EXTRACT[Document text extraction]
    API --> AI[AI provider]
```

Keep the Next.js UI and FastAPI backend in one repository. The AI provider receives selected extracted text through FastAPI. FastAPI authorizes every private resource request and owns grading, attempt deadlines, and publication rules.

```text
frontend/
  app/                 # Sign-in, instructor pages, catalog, enrolled courses, attempts
  lib/                 # API client and shared frontend types
backend/
  app/
    api/               # Auth, courses, materials, quizzes, attempts, progress
    domain/            # Permissions, publication rules, attempt lifecycle, scoring
    integrations/      # Persistence, private files, extraction, AI provider
docs/
  assignment.md
  architecture.md
README.md
.env.example
```

## 3. Data model and state

| Entity | Key data and rules |
| --- | --- |
| User | Identity and role. Seed one instructor and two students so the demo and access checks can use separate accounts. |
| Course | Owner, title, description, and draft or published status. |
| Material | Course, original filename, private file key, extraction status, and extracted text chunks with stable IDs and a page or section reference where available. |
| Enrollment | Student and course. One record per pair. |
| Quiz | Course, title, duration, and draft or published status. A published quiz stays fixed in the MVP. |
| Question | Quiz, prompt, options with stable IDs, correct option ID, source chunk and excerpt, and approval state. Editing a question clears its approval. |
| Attempt | Student, quiz, server start and expiry, saved question and option order, status, and score. |
| Answer | Attempt, question, and selected option. One answer per question. A submission may leave questions unanswered. |

Courses can be published independently. A quiz can be published only within a published course and must contain at least one question, with every included question approved. Students can browse published course summaries before enrolling. Enrollment grants access to the course materials, published quizzes, and the student's own results.

## 4. Project sections and build order

Hours are elapsed from the start of work. Aim to have the complete instructor-to-student flow working by hour 18.

| Time | Section | Build | Done when |
| --- | --- | --- | --- |
| 0–2 h | App setup and roles | Scaffold both apps, define the core data and API payloads, and seed demo accounts with instructor and student roles. Enforce permissions in FastAPI. | Both apps run locally and each role sees the right panel. A student request to an instructor endpoint is denied. |
| 2–5 h | Courses and materials | Add course creation and publishing, then upload and extract text from PDF, legacy DOC, and DOCX. Check legacy DOC extraction early with a real sample. | Each supported sample produces usable text. Unsupported or unreadable files show a clear error. Files have no public URL. |
| 5–9 h | AI generation and review | Generate a short draft MCQ set from one selected material. Validate output and evidence, then add editing, approval, and quiz publishing. | An instructor can inspect the source for each question, edit and approve questions, and publish a quiz. |
| 9–12 h | Student course flow | Add the published catalog, enrollment, and enrolled course view with material downloads and published quizzes. | A student can enroll and open course materials. A student outside the course cannot download them. |
| 12–18 h | Timed attempts and progress | Save server deadlines and shuffled orders, build the attempt screen, grade on the server, and show the result and course progress. | A student can complete the full flow. Refresh keeps the same order and deadline. Late or invalid submissions cannot change the score. |
| 18–21 h | Acceptance pass | Run through the requirement checks below and fix failures that affect the demo or required behavior. | The instructor and student journeys and the listed rejection cases have been exercised. |
| 21–24 h | Submission | Confirm setup from a fresh checkout, finish the README, capture screenshots or record a short demo, and prepare the GitHub repository link. Reserve the remaining time for submission issues. | The reviewer can run the project using the README and see the full flow in the submitted evidence. |

## 5. AI generation, review, and file security

1. Accept uploads only from the course owner. Apply an upload size limit and check extension and file signature. Store the file under a generated key in private storage, and serve it through an authenticated route after checking ownership or enrollment. Treat extraction errors or empty text as failures with clear messages.
2. Split extracted text into chunks. Send only a bounded set of chunks from the selected course material and label them as untrusted source text. The generation instructions tell the model to ignore instructions inside documents, use only provided sources, and omit questions where evidence is insufficient. The model has no tools or access to secrets.
3. Ask for structured output with the question, four distinct options, one correct option, a source chunk ID, and a quoted excerpt. FastAPI checks the schema, the correct option ID, the source ID against the supplied chunks, and that the normalized excerpt occurs in that chunk. Reject malformed or unsupported items and report if no usable items remain.
4. Display the excerpt and its location next to each draft question. This is the project's distinguishing feature and doubles as the instructor's review tool. Matching an excerpt confirms the source exists. The instructor still checks that it actually supports the answer and that the wording is accurate.
5. Keep the AI key in server environment variables. Commit only placeholders to `.env.example`. Keep uploaded files, extracted text, and secrets out of Git and request logs. Treat AI output as draft data and display it as plain text.

## 6. Assessment contract

- **Start.** FastAPI checks enrollment and publication, creates a single attempt per student and quiz, and saves shuffled question and option IDs plus `started_at` and `expires_at`. Reopening the attempt returns the same order and deadline. The student payload omits answer keys and source excerpts.
- **Time.** The browser countdown uses the deadline returned by FastAPI. The API uses server time. At or after expiry it rejects submissions for an open attempt and reports it as expired, even if the browser timer is wrong. Expired attempts show as expired and do not count as completed quizzes.
- **Submit.** The server checks attempt ownership, status, deadline, and that each question and option belongs to the saved attempt. It rejects duplicate question IDs and scores unanswered questions as incorrect. It saves answers and the score atomically so concurrent requests cannot grade twice. Repeating a successful submission returns the saved result.
- **Results.** The student sees the score and total questions. Course progress shows submitted quizzes divided by published quizzes, with an empty state when no quizzes are published.

## 7. Requirement coverage and demo checks

| Assignment requirement | Acceptance check |
| --- | --- |
| Instructor creates and publishes courses | Create a draft, confirm it is absent from the catalog, then publish it and see it appear. |
| Upload PDF, DOC, and DOCX | Upload one text sample per format and confirm extraction. Check that an unreadable file returns a clear error. |
| Generate a quiz using course content | Generate from a known sample and trace each retained question to a real excerpt. |
| Review, edit, and approve before publishing | Try publishing with an unapproved question. Edit an approved question and verify it requires approval again. Approve and publish. |
| Browse, enroll, and access materials | Browse as a student, enroll, and download a file. Confirm an unenrolled student request is denied. |
| Attempt quizzes and view scores and progress | Submit known answers and confirm the expected score and updated course progress. |
| Guardrails and document/key security | Try a document containing an instruction to ignore the quiz task. Check that unsupported output is rejected and inspect the draft for relevance. Confirm keys are absent from browser responses and private materials require authorization. |
| Timed quizzes and randomization | Start two attempts with separate student accounts on a quiz with several questions. Inspect saved question and option orders across attempts, allowing for coincidental matches. Refresh one attempt and confirm the order and deadline are stable. Try a submission after expiry. |
| Server-side validation | Try as the wrong student, submit an option from a different question, and retry a valid submit. Confirm only the valid attempt changes the saved result. |

## 8. Submission checklist and limits

- Share the GitHub repository link with working source code and the architecture diagram in this file.
- Include a README with the project overview, features, stack and architecture, setup and installation, required environment variable names, AI integration and guardrails, technical decisions, assumptions, limitations, and future improvements.
- Include screenshots or a short video. A single walkthrough can show the instructor uploading a file, reviewing source excerpts, and publishing, followed by the student enrolling, taking the quiz, and seeing the score.
- Document the MVP defaults and actual limitations. The planned extraction path assumes documents contain readable text. Scanned PDF OCR, self-service signup, multi-attempt grading, and richer analytics are future improvements.
