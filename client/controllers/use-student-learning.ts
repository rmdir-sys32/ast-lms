"use client";

import { useCallback, useEffect, useState } from "react";
import {
  getQuizAttempt,
  downloadMaterial,
  enrollInCourse,
  listCourseProgress,
  listCourseQuizzes,
  listMaterials,
  listPublishedCourses,
  startQuizAttempt,
  submitQuizAttempt,
  type Attempt,
  type AttemptResult,
  type Course,
  type CourseProgress,
  type Material,
  type Quiz,
} from "@/models/student-client";

export function useStudentLearning(studentId: string, courseId?: string, section: "materials" | "quizzes" = "materials") {
  const [contentLoading, setContentLoading] = useState(false);
  const [courses, setCourses] = useState<Course[]>([]);
  const [progress, setProgress] = useState<CourseProgress[]>([]);
  const [joiningKeys, setJoiningKeys] = useState<Record<string, string>>({});
  const [enrollmentErrors, setEnrollmentErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busyKey, setBusyKey] = useState("");
  const [materialsCourseId, setMaterialsCourseId] = useState<string | null>(null);
  const [materials, setMaterials] = useState<Record<string, Material[]>>({});
  const [quizCourseId, setQuizCourseId] = useState<string | null>(null);
  const [quizzes, setQuizzes] = useState<Record<string, Quiz[]>>({});
  const [activeAttempt, setActiveAttempt] = useState<Attempt | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [scores, setScores] = useState<Record<string, Pick<AttemptResult, "score" | "total_questions">>>({});
  const [attemptQuizId, setAttemptQuizId] = useState("");
  const [submittedQuizId, setSubmittedQuizId] = useState("");

  function recordScore(id: string, attempt: Attempt | AttemptResult) {
    const { score, total_questions } = attempt;
    if (attempt.status === "submitted" && score !== null && total_questions && total_questions > 0) {
      setScores(current => ({ ...current, [id]: { score, total_questions } }));
    }
  }

  const refresh = useCallback(async () => {
    const [courseResult, progressResult] = await Promise.allSettled([
      listPublishedCourses(),
      listCourseProgress(),
    ]);
    if (courseResult.status === "rejected") throw courseResult.reason;
    setCourses(courseResult.value);
    if (progressResult.status === "fulfilled") {
      setProgress(progressResult.value);
    } else {
      setError(progressResult.reason instanceof Error ? progressResult.reason.message : "Could not load course progress.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      refresh()
        .catch((cause: unknown) => {
          if (active) setError(cause instanceof Error ? cause.message : "Could not load courses.");
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [refresh]);

  useEffect(() => {
    if (!courseId || loading || !progress.some((item) => item.course_id === courseId)) return;
    let active = true;
    const timer = window.setTimeout(async () => {
      setContentLoading(true); setError(""); setMaterialsCourseId(null); setQuizCourseId(null);
      try {
        if (section === "materials") {
          const rows = await listMaterials(courseId);
          if (active) { setMaterials((current) => ({ ...current, [courseId]: rows })); setMaterialsCourseId(courseId); }
        } else {
          const rows = await listCourseQuizzes(courseId);
          if (!active) return;
          for (const quiz of rows) {
            try {
              const id = localStorage.getItem(`ast-quiz:${studentId}:${quiz.id}`);
              if (id && /^[0-9a-f-]{36}$/i.test(id)) {
                void getQuizAttempt(id).then(attempt => {
                  if (active) recordScore(quiz.id, attempt);
                }).catch(() => { /* Reopening the quiz retries the lookup. */ });
              }
            } catch { break; }
          }
          if (active) { setQuizzes((current) => ({ ...current, [courseId]: rows })); setQuizCourseId(courseId); }
        }
      } catch (cause) {
        if (active) setError(cause instanceof Error ? cause.message : "Could not load course content.");
      } finally { if (active) setContentLoading(false); }
    }, 0);
    return () => { active = false; window.clearTimeout(timer); };
  }, [courseId, section, loading, progress, studentId]);

  function setJoiningKey(courseId: string, value: string) {
    setJoiningKeys((current) => ({ ...current, [courseId]: value }));
    setEnrollmentErrors((current) => ({ ...current, [courseId]: "" }));
  }

  async function handleEnroll(course: Course) {
    const passkey = joiningKeys[course.id]?.trim();
    if (!passkey) {
      setEnrollmentErrors((current) => ({ ...current, [course.id]: "Enter the joining key shared by your instructor." }));
      return;
    }
    setError("");
    setEnrollmentErrors((current) => ({ ...current, [course.id]: "" }));
    setBusyKey(`enroll:${course.id}`);
    setError("");
    setMessage("");
    try {
      await enrollInCourse(course.id, passkey);
      await refresh();
      setJoiningKey(course.id, "");
      setMessage(`Enrolled in ${course.title}.`);
    } catch (cause) {
      setEnrollmentErrors((current) => ({
        ...current,
        [course.id]: cause instanceof Error ? cause.message : "Could not enroll in this course.",
      }));
    } finally {
      setBusyKey("");
    }
  }

  async function handleStartQuiz(quiz: Quiz) {
    setBusyKey(`attempt:${quiz.id}`);
    setError("");
    setSubmittedQuizId("");
    try {
      const attempt = await startQuizAttempt(quiz.id);
      setAttemptQuizId(quiz.id);
      try { localStorage.setItem(`ast-quiz:${studentId}:${quiz.id}`, attempt.id); }
      catch { /* Scores remain available in memory when storage is blocked. */ }
      if (attempt.status === "submitted") {
        setActiveAttempt(attempt);
        setAnswers({});
        recordScore(quiz.id, attempt);
        return;
      }
      setActiveAttempt(attempt);
      try {
        const savedAnswers = sessionStorage.getItem(`ast-attempt:${attempt.id}`);
        setAnswers(savedAnswers ? JSON.parse(savedAnswers) as Record<string, string> : {});
      } catch {
        setAnswers({});
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not open this quiz.");
    } finally {
      setBusyKey("");
    }
  }

  function selectAnswer(questionId: string, optionId: string) {
    setAnswers((current) => {
      const next = { ...current, [questionId]: optionId };
      if (activeAttempt) sessionStorage.setItem(`ast-attempt:${activeAttempt.id}`, JSON.stringify(next));
      return next;
    });
  }

  async function handleSubmitAttempt() {
    if (!activeAttempt) return;
    setBusyKey(`submit:${activeAttempt.id}`);
    setError("");
    try {
      const saved = await submitQuizAttempt(
        activeAttempt.id,
        Object.entries(answers).map(([question_id, selected_option_id]) => ({ question_id, selected_option_id })),
      );
      recordScore(attemptQuizId, saved);
      setSubmittedQuizId(attemptQuizId);
      setActiveAttempt(null);
      sessionStorage.removeItem(`ast-attempt:${saved.id}`);
      await refresh();
    } catch (cause) {
      if (cause instanceof Error && cause.message.toLowerCase().includes("expired")) {
        setActiveAttempt({ ...activeAttempt, status: "expired" });
      }
      setError(cause instanceof Error ? cause.message : "Could not submit this quiz.");
    } finally {
      setBusyKey("");
    }
  }

  async function handleDownload(material: Material) {
    setBusyKey(`download:${material.id}`);
    setError("");
    try {
      const blob = await downloadMaterial(material.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = material.original_filename;
      link.click();
      URL.revokeObjectURL(url);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not download this material.");
    } finally {
      setBusyKey("");
    }
  }

  return {
    courses,
    contentLoading,
    progress,
    joiningKeys,
    enrollmentErrors,
    loading,
    error,
    message,
    busyKey,
    materialsCourseId,
    materials,
    quizCourseId,
    quizzes,
    activeAttempt,
    answers,
    scores,
    submittedQuizId,
    handleEnroll,
    setJoiningKey,
    handleStartQuiz,
    selectAnswer,
    handleSubmitAttempt,
    handleDownload,
    closeAttempt: () => setActiveAttempt(null),
    clearMessage: () => setMessage(""),
  };
}
