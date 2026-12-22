Technical Assignment: AI-Powered LMS & Assessment Platform
Time Limit: 24 Hours
Objective
Build a basic AI-powered Learning Management System where instructors can create courses using uploaded study materials, generate quizzes with AI, and publish them for students.
Core Requirements
1. Instructor Panel
Create and publish courses.
Upload PDF or DOC/DOCX study materials.
Generate quizzes and questions from uploaded content using an AI model.
Review, edit, and approve AI-generated questions before publishing.
2. Student Panel
Browse and enroll in published courses.
Access course materials.
Attempt quizzes and view scores and progress.
3. AI & Security
AI-generated questions must be based on uploaded course materials.
Implement basic guardrails against irrelevant or misleading AI responses and prompt injection.
Keep uploaded documents and API keys secure.
4. Assessment
Support timed quizzes.
Randomize questions and answer options.
Validate submissions on the server.
Submission Requirements
Share the GitHub repository link with working source code.
Include a detailed README.md explaining:
Project overview and features.
Tech stack and architectureTechnical Assignment: AI-Powered LMS & Assessment Platform
Time Limit: 24 Hours
Objective
Build a basic AI-powered Learning Management System where instructors can create courses using uploaded study materials, generate quizzes with AI, and publish them for students.
Core Requirements
1. Instructor Panel
Create and publish courses.
Upload PDF or DOC/DOCX study materials.
Generate quizzes and questions from uploaded content using an AI model.
Review, edit, and approve AI-generated questions before publishing.
2. Student Panel
Browse and enroll in published courses.
Access course materials.
Attempt quizzes and view scores and progress.
3. AI & Security
AI-generated questions must be based on uploaded course materials.
Implement basic guardrails against irrelevant or misleading AI responses and prompt injection.
Keep uploaded documents and API keys secure.
4. Assessment
Support timed quizzes.
Randomize questions and answer options.
Validate submissions on the server.
Submission Requirements
Share the GitHub repository link with working source code.
Include a detailed README.md explaining:
Project overview and features.
Tech stack and architecture.
Setup and installation instructions.
Environment variables required (do not expose API keys).
AI integration and guardrail implementation.
Important design and technical decisions.
Known limitations and future improvements.
Include screenshots or a short demo video.
Add an architecture diagram if possible.
Deadline: Submit within 24 hours of receiving this assignment.
Note: Focus on a working end-to-end implementation rather than building every feature. You may use modern frameworks, tools, AI models, and external AI APIs of your choice. Clearly document any assumptions or incomplete features.

## Implementation status

- **Instructor panel:** Course create/publish, private PDF/DOCX upload, AI quiz generation from stored materials, persisted draft review, per-question approval, publication, and instructor-authorized quiz deletion are implemented. Question editing is available through the backend API; a matching instructor UI editor remains a frontend follow-up.
- **Student panel:** Published course catalog/enrollment, access-controlled materials, timed quiz attempts, saved results, and progress are implemented. Live quiz completion showed 2/2.
- **AI and security:** OpenRouter quiz generation uses extracted document text, ignores instructions in uploaded content, and validates supporting excerpts against stored source chunks. Supabase Auth roles, course ownership, enrollment, and private storage access are checked server-side. API keys remain server-side.
- **Assessment:** The backend snapshots randomized question and option order, enforces attempt expiry, validates submitted IDs, and grades on the server. Legacy binary `.doc` files are not supported; use PDF or DOCX. AI generation also accepts TXT.
- **Verification limits:** The recorded live test used an existing configured Supabase project. Empty-project Supabase bootstrap remains unverified. Free OpenRouter models can return rate limits or empty responses; the explicit free model in `backend/.env.example` produced a valid quiz in a live test.
Setup and installation instructions.
Environment variables required (do not expose API keys).
AI integration and guardrail implementation.
Important design and technical decisions.
Known limitations and future improvements.
Include screenshots or a short demo video.
Add an architecture diagram if possible.
Deadline: Submit within 24 hours of receiving this assignment.
Note: Focus on a working end-to-end implementation rather than building every feature. You may use modern frameworks, tools, AI models, and external AI APIs of your choice. Clearly document any assumptions or incomplete features.
