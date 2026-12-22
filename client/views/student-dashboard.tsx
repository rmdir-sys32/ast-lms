"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Add01Icon,
  MoreVerticalIcon,
  Cancel01Icon,
  CheckmarkCircle02Icon,
  Download01Icon,
  Logout01Icon,
  Rocket01Icon,
} from "@hugeicons/core-free-icons";
import { useStudentLearning } from "@/controllers/use-student-learning";
import type { ApplicationProfile } from "@/models/auth";
import { IconAction as Button } from "@/components/icon-action";
import { CourseRemovalButton } from "@/views/course-removal-button";

export function StudentDashboard({
  profile,
  onSignOut,
  courseId,
}: {
  profile: ApplicationProfile;
  onSignOut: () => void;
  courseId?: string;
}) {
  const quizzesTab = useSearchParams().get("tab") === "quizzes";
  const learning = useStudentLearning(profile.id, courseId, quizzesTab ? "quizzes" : "materials");
  const enrolled = useMemo(() => new Map(learning.progress.map((item) => [item.course_id, item])), [learning.progress]);
  const enrolledCourses = learning.courses.filter((course) => enrolled.has(course.id) && (!courseId || course.id === courseId));
  const availableCourses = learning.courses.filter((course) => !enrolled.has(course.id));

  useEffect(() => {
    if (courseId && !quizzesTab) return;
    const targetId = learning.activeAttempt ? "active-quiz-attempt" : learning.submittedQuizId ? `score-${learning.submittedQuizId}` : null;
    if (!targetId) return;
    const target = document.getElementById(targetId);
    target?.scrollIntoView({ behavior: "smooth", block: "start" });
    target?.focus({ preventScroll: true });
  }, [learning.activeAttempt, learning.submittedQuizId, courseId, quizzesTab, learning.quizCourseId]);

  return (
    <main className="min-h-svh bg-[#f4f7ff] text-[#17223a]">
      <header className="bg-[#1a5bfa] text-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-5 px-5 py-8 sm:px-8 lg:py-10">
          <div className="min-w-0 flex-1">
            {courseId && <Link href="/dashboard" className="mb-3 block text-sm underline">Back to dashboard</Link>}
            <p className="text-sm font-medium text-white/80">AST LMS · Student</p>
            <h1 className="mt-2 break-words text-3xl font-medium tracking-[-0.025em] sm:text-4xl">{courseId ? enrolledCourses[0]?.title ?? "Course" : `Welcome, ${profile.display_name}`}</h1>
            {courseId && enrolledCourses[0]?.description && <p className="mt-3 break-words text-white/85">{enrolledCourses[0].description}</p>}
          </div>
          <div className="flex items-center gap-2">
          {courseId && enrolledCourses[0] && <CourseRemovalButton courseId={courseId} courseTitle={enrolledCourses[0].title} returnTo="/dashboard" />}
          <Button variant="outline" className="border-white/50 bg-white text-[#123b9f] hover:bg-[#eff5ff]" onPress={onSignOut}>
            <HugeiconsIcon icon={Logout01Icon} aria-hidden="true" />
            Sign out
          </Button>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-8 sm:px-8 lg:py-10">
        {learning.error && !learning.activeAttempt && (
          <p role="alert" className="rounded-[15px] border border-[#e8b4b4] bg-[#fff5f5] px-4 py-3 text-sm leading-6 text-[#8b2525]">
            {learning.error}
          </p>
        )}
        {learning.message && (
          <p role="status" className="rounded-[15px] bg-[#e6f5ee] px-4 py-3 text-sm leading-6 text-[#17633d]">
            {learning.message}
          </p>
        )}

        {courseId && <nav aria-label="Course sections" className="flex flex-wrap gap-2 border-b border-[#d8e1f0] pb-3">
          <Link href={`/dashboard/courses/${courseId}`} aria-current={!quizzesTab ? "page" : undefined} className={`inline-flex min-h-11 items-center rounded-md px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1a5bfa] ${!quizzesTab ? "bg-[#1a5bfa] text-white" : "bg-white"}`}>Materials</Link>
          <Link href={`/dashboard/courses/${courseId}?tab=quizzes`} aria-current={quizzesTab ? "page" : undefined} className={`inline-flex min-h-11 items-center rounded-md px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1a5bfa] ${quizzesTab ? "bg-[#1a5bfa] text-white" : "bg-white"}`}>Quizzes</Link>
        </nav>}

        <div hidden={!!courseId && !quizzesTab} className={courseId && !quizzesTab ? "hidden" : "contents"}>
        {learning.activeAttempt && (
          <QuizAttempt
            attempt={learning.activeAttempt}
            answers={learning.answers}
            error={learning.error}
            busy={learning.busyKey === `submit:${learning.activeAttempt.id}`}
            onSelect={learning.selectAnswer}
            onSubmit={learning.handleSubmitAttempt}
            onClose={learning.closeAttempt}
          />
        )}

        </div>

        <section aria-labelledby={courseId ? undefined : "my-courses-heading"} aria-label={courseId ? (quizzesTab ? "Quizzes" : "Materials") : undefined}>
          {!courseId && <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 id="my-courses-heading" className="text-xl font-semibold tracking-[-0.02em]">My courses</h2>

            </div>
            <p className="rounded-full bg-[#bfdbfe] px-4 py-2 text-sm font-medium text-[#123b9f]">
              {learning.loading ? "Loading courses" : `${enrolledCourses.length} enrolled`}
            </p>
          </div>}
          {learning.loading ? (
            <p role="status" className="rounded-[15px] border border-[#d8e1f0] bg-white px-5 py-8 text-sm text-[#505b70]">Loading your courses…</p>
          ) : enrolledCourses.length === 0 ? (
            <p className="rounded-[15px] border border-[#d8e1f0] bg-white px-5 py-8 text-sm text-[#505b70]">{courseId ? "Course not found or you are not enrolled." : "No enrolled courses."}</p>
          ) : (
            <div className="divide-y divide-[#d8e1f0] rounded-[15px] border border-[#d8e1f0] bg-white">
              {enrolledCourses.map((course) => {
                const courseProgress = enrolled.get(course.id)!;
                const percent = courseProgress.published_quizzes
                  ? Math.min(100, Math.round((courseProgress.submitted_quizzes / courseProgress.published_quizzes) * 100))
                  : 0;
                const materialsOpen = learning.materialsCourseId === course.id;
                const quizzesOpen = learning.quizCourseId === course.id;
                return (
                  <article key={course.id} className="p-5 sm:p-6">
                    {!courseId && <div className="flex flex-wrap items-start justify-between gap-5">
                      <div className="min-w-0 flex-1">
                        <h3 className="text-lg font-semibold"><Link href={`/dashboard/courses/${course.id}`} className="text-[#123b9f] hover:underline">{course.title}</Link></h3>
                        {course.description && <p className="mt-2 max-w-3xl text-sm leading-6 text-[#505b70]">{course.description}</p>}
                        <div className="mt-4 max-w-md">
                          <div className="flex justify-between gap-4 text-xs text-[#505b70]">
                            <span>Quiz progress</span>
                            <span>{courseProgress.published_quizzes ? `${courseProgress.submitted_quizzes} of ${courseProgress.published_quizzes} completed` : "No published quizzes yet"}</span>
                          </div>
                          {courseProgress.published_quizzes > 0 && (
                            <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#e8efff]" role="progressbar" aria-label={`${course.title} quiz progress`} aria-valuemin={0} aria-valuemax={courseProgress.published_quizzes} aria-valuenow={Math.min(courseProgress.submitted_quizzes, courseProgress.published_quizzes)}>
                              <div className="h-full rounded-full bg-[#1a5bfa] transition-[width]" style={{ width: `${percent}%` }} />
                            </div>
                          )}
                        </div>
                      </div>
                      {courseId ? (<div className="flex gap-2"><CourseRemovalButton courseId={course.id} courseTitle={course.title} returnTo="/dashboard" /></div>) : (
                        <details className="relative shrink-0">
                          <summary aria-label={`Course actions: ${course.title}`} className="flex size-10 cursor-pointer list-none items-center justify-center rounded-md border border-[#d8e1f0] text-xl [&::-webkit-details-marker]:hidden"><HugeiconsIcon icon={MoreVerticalIcon} size={20} aria-hidden="true" /></summary>
                          <div className="absolute right-0 z-10 mt-2 grid w-44 rounded-md border border-[#d8e1f0] bg-white p-1 text-sm shadow-lg">
                            <Link href={`/dashboard/courses/${course.id}`} className="rounded px-3 py-2 hover:bg-[#f4f7ff]">Open course</Link>
                            <Link href={`/dashboard/courses/${course.id}?tab=quizzes`} className="rounded px-3 py-2 hover:bg-[#f4f7ff]">Quizzes</Link>
                          </div>
                        </details>
                      )}
                    </div>}

                    {courseId && learning.contentLoading && <p role="status" className="mt-4 text-sm">Loading course content...</p>}
                    {courseId && !quizzesTab && materialsOpen && (
                      <div className="py-1">
                        <h4 className="font-semibold">Course materials</h4>
                        {(learning.materials[course.id] ?? []).length === 0 ? (
                          <p className="mt-2 text-sm text-[#505b70]">No materials yet.</p>
                        ) : (
                          <ul className="mt-2 divide-y divide-[#e7edf7]">
                            {learning.materials[course.id].map((material) => (
                              <li key={material.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                                <div className="min-w-0">
                                  <p className="break-all text-sm font-medium">{material.original_filename}</p>
                                  <p className="mt-1 text-xs text-[#505b70]">{material.extraction_status === "ready" ? "Ready to study" : material.extraction_status === "pending" ? "Preparing text" : "Text extraction failed"}</p>
                                </div>
                                <Button size="sm" variant="outline" isDisabled={learning.busyKey === `download:${material.id}`} onPress={() => void learning.handleDownload(material)}>
                                  <HugeiconsIcon icon={Download01Icon} aria-hidden="true" />
                                  Download
                                </Button>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}

                    {courseId && quizzesTab && quizzesOpen && (
                      <div className="py-1">
                        <h4 className="font-semibold">Published quizzes</h4>
                        {(learning.quizzes[course.id] ?? []).length === 0 ? (
                          <p className="mt-2 text-sm text-[#505b70]">No published quizzes yet.</p>
                        ) : (
                          <ul className="mt-2 divide-y divide-[#e7edf7]">
                            {learning.quizzes[course.id].map((quiz) => (
                              <li key={quiz.id} id={`score-${quiz.id}`} tabIndex={-1} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 py-4 sm:grid-cols-[minmax(0,1fr)_12rem_auto]">
                                <div>
                                  <p className="font-medium wrap-anywhere">{quiz.title}</p>
                                  <p className="mt-1 text-sm text-[#505b70]">{Math.ceil(quiz.duration_seconds / 60)} minute{quiz.duration_seconds >= 120 ? "s" : ""}</p>
                                </div>
                                <div className="col-span-2 row-start-2 text-sm tabular-nums sm:col-span-1 sm:row-auto">
                                  {learning.scores[quiz.id] && <QuizScore {...learning.scores[quiz.id]} title={quiz.title} />}
                                </div>
                                <Button size="sm" className="bg-[#1a5bfa] text-white hover:bg-[#1549ce]" isDisabled={learning.busyKey === `attempt:${quiz.id}`} onPress={() => void learning.handleStartQuiz(quiz)}>
                                  <HugeiconsIcon icon={Rocket01Icon} aria-hidden="true" />
                                  {learning.busyKey === `attempt:${quiz.id}` ? "Opening…" : learning.scores[quiz.id] ? "Review quiz" : "Start quiz"}
                                </Button>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          )}
        </section>

        <section aria-labelledby="course-catalog-heading" hidden={!!courseId}>
          <div className="mb-5">
            <h2 id="course-catalog-heading" className="text-xl font-semibold tracking-[-0.02em]">Course catalog</h2>

          </div>
          {learning.loading ? (
            <p role="status" className="rounded-[15px] border border-[#d8e1f0] bg-white px-5 py-7 text-sm text-[#505b70]">Loading the course catalog…</p>
          ) : learning.error && learning.courses.length === 0 ? (
            <p role="status" className="rounded-[15px] border border-[#d8e1f0] bg-white px-5 py-7 text-sm text-[#505b70]">The course catalog is unavailable. Reload the page to try again.</p>
          ) : availableCourses.length === 0 ? (
            <p className="rounded-[15px] border border-[#d8e1f0] bg-white px-5 py-7 text-sm text-[#505b70]">You are enrolled in every available course.</p>
          ) : (
            <div className="divide-y divide-[#d8e1f0] rounded-[15px] border border-[#d8e1f0] bg-white">
              {availableCourses.map((course) => (
                <article key={course.id} className="grid gap-5 p-5 sm:p-6 sm:grid-cols-[minmax(0,1fr)_minmax(14rem,18rem)] sm:items-end">
                  <div className="min-w-0 flex-1">
                    <h3 className="font-semibold">{course.title}</h3>
                    {course.description && <p className="mt-2 max-w-3xl text-sm leading-6 text-[#505b70]">{course.description}</p>}
                  </div>
                  <form className="grid gap-2" onSubmit={(event) => { event.preventDefault(); void learning.handleEnroll(course); }}>
                    <label htmlFor={`joining-key-${course.id}`} className="text-sm font-medium">Joining key</label>
                    <div className="flex flex-wrap gap-2">
                      <input
                        id={`joining-key-${course.id}`}
                        type="text"
                        autoComplete="off"
                        maxLength={32}
                        required
                        aria-describedby={learning.enrollmentErrors[course.id] ? `joining-key-error-${course.id}` : undefined}
                        value={learning.joiningKeys[course.id] ?? ""}
                        onChange={(event) => learning.setJoiningKey(course.id, event.target.value)}
                        placeholder="Enter the key from your instructor"
                        className="h-9 min-w-0 flex-1 rounded-md border border-[#d8e1f0] bg-white px-3 text-sm outline-none placeholder:text-[#737e92] focus-visible:ring-2 focus-visible:ring-[#1a5bfa]"
                      />
                      <Button type="submit" className="bg-[#1a5bfa] text-white hover:bg-[#1549ce]" isDisabled={learning.busyKey === `enroll:${course.id}`}>
                        <HugeiconsIcon icon={Add01Icon} aria-hidden="true" />
                        {learning.busyKey === `enroll:${course.id}` ? "Enrolling…" : "Enroll"}
                      </Button>
                    </div>
                    {learning.enrollmentErrors[course.id] && <p id={`joining-key-error-${course.id}`} role="alert" className="text-sm leading-5 text-[#8b2525]">{learning.enrollmentErrors[course.id]}</p>}
                  </form>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

function QuizAttempt({
  attempt,
  answers,
  error,
  busy,
  onSelect,
  onSubmit,
  onClose,
}: {
  attempt: NonNullable<ReturnType<typeof useStudentLearning>["activeAttempt"]>;
  answers: Record<string, string>;
  error: string;
  busy: boolean;
  onSelect: (questionId: string, optionId: string) => void;
  onSubmit: () => void;
  onClose: () => void;
}) {
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    if (attempt.status !== "in_progress") return;
    const initialTimer = window.setTimeout(() => setNow(Date.now()), 0);
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => {
      window.clearTimeout(initialTimer);
      window.clearInterval(timer);
    };
  }, [attempt.status]);

  const secondsLeft = now === null ? null : Math.max(0, Math.ceil((new Date(attempt.expires_at).getTime() - now) / 1000));
  const timerText = secondsLeft === null
    ? "Starting timer…"
    : `${Math.floor(secondsLeft / 60).toString().padStart(2, "0")}:${(secondsLeft % 60).toString().padStart(2, "0")}`;

  if (attempt.status === "submitted") {
    return (
      <section aria-labelledby="quiz-saved-heading" className="rounded-[15px] border border-[#d8e1f0] bg-white p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 id="quiz-saved-heading" className="font-semibold">This quiz is already submitted</h2>
            <p className="mt-1 text-sm text-[#505b70]">Your saved score is {attempt.score ?? 0} of {attempt.total_questions ?? 0}.</p>
          </div>
          <Button variant="outline" onPress={onClose}><HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />Close</Button>
        </div>
        <ol className="mt-5 divide-y divide-[#e7edf7]">
          {attempt.questions.map((question, index) => (
            <li key={question.id} className="py-4">
              <p className="font-medium">{index + 1}. {question.prompt}</p>
              <ol className="mt-2 list-inside list-[upper-alpha] space-y-1 text-sm text-[#505b70]">
                {question.options.map((option) => <li key={option.id} className={question.selected_option_id === option.id ? "font-semibold text-[#123b9f]" : ""}>{option.text}{question.selected_option_id === option.id ? " — Your answer" : ""}</li>)}
              </ol>
            </li>
          ))}
        </ol>
      </section>
    );
  }

  if (attempt.status === "expired" || secondsLeft === 0) {
    return (
      <section aria-labelledby="quiz-expired-heading" className="rounded-[15px] border border-[#e8b4b4] bg-white p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 id="quiz-expired-heading" className="font-semibold">This quiz attempt has expired</h2>
            <p className="mt-1 text-sm text-[#505b70]">The server deadline has passed, so answers can no longer be submitted.</p>
          </div>
          <Button variant="outline" onPress={onClose}><HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />Close</Button>
        </div>
      </section>
    );
  }

  return (
    <section id="active-quiz-attempt" tabIndex={-1} aria-labelledby="quiz-attempt-heading" className="scroll-mt-4 rounded-[15px] border border-[#d8e1f0] bg-white p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#d8e1f0] pb-4">
        <div>
          <h2 id="quiz-attempt-heading" tabIndex={-1} className="text-lg font-semibold">Quiz in progress</h2>

        </div>
        <p className={`rounded-md px-3 py-2 font-mono text-sm font-semibold tabular-nums ${secondsLeft !== null && secondsLeft < 60 ? "bg-[#fff5f5] text-[#8b2525]" : "bg-[#e8efff] text-[#123b9f]"}`} aria-live="polite">{timerText}</p>
      </div>
      <form onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
        <div className="divide-y divide-[#e7edf7]">
          {attempt.questions.map((question, index) => (
            <fieldset key={question.id} className="grid gap-3 py-5" disabled={busy}>
              <legend className="font-medium">{index + 1}. {question.prompt}</legend>
              <div className="grid gap-2 sm:grid-cols-2">
                {question.options.map((option) => (
                  <label key={option.id} className={`flex cursor-pointer items-start gap-3 rounded-md border px-3 py-3 text-sm leading-5 transition-colors ${answers[question.id] === option.id ? "border-[#1a5bfa] bg-[#f4f7ff]" : "border-[#d8e1f0] hover:bg-[#f8faff]"}`}>
                    <input type="radio" name={`answer-${question.id}`} value={option.id} checked={answers[question.id] === option.id} onChange={() => onSelect(question.id, option.id)} className="mt-0.5 accent-[#1a5bfa]" />
                    <span>{option.text}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
        </div>
        {error && <p role="alert" className="mb-4 rounded-[15px] border border-[#e8b4b4] bg-[#fff5f5] px-4 py-3 text-sm leading-6 text-[#8b2525]">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2 border-t border-[#d8e1f0] pt-4">
          <p className="mr-auto self-center text-sm text-[#505b70]">{Object.keys(answers).length} of {attempt.questions.length} answered</p>
          <Button type="button" variant="outline" isDisabled={busy} onPress={onClose}><HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />Close quiz</Button>
          <Button type="submit" className="bg-[#1a5bfa] text-white hover:bg-[#1549ce]" isDisabled={busy || secondsLeft === 0 || secondsLeft === null}><HugeiconsIcon icon={CheckmarkCircle02Icon} aria-hidden="true" />{busy ? "Submitting…" : "Submit quiz"}</Button>
        </div>
      </form>
    </section>
  );
}

function QuizScore({ title, score, total_questions: total }: { title: string; score: number; total_questions: number }) {
  const percent = Math.round(100 * score / total);
  return (
    <>
      <div className="mb-1 flex justify-between gap-2">
        <span>Score <strong>{score} / {total}</strong></span>
        <span>{percent}%</span>
      </div>
      <div role="meter" aria-label={`${title} score`} aria-valuemin={0} aria-valuemax={total} aria-valuenow={score}
        className="h-2 overflow-hidden rounded-full bg-[#e8efff]">
        <div className="h-full rounded-full bg-[#1a5bfa]" style={{ width: `${percent}%` }} />
      </div>
    </>
  );
}
