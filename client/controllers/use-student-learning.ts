"use client";

import { useCallback, useEffect, useState } from "react";
import {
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

export function useStudentLearning() {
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
  const [result, setResult] = useState<AttemptResult | null>(null);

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

  async function toggleMaterials(courseId: string) {
    if (materialsCourseId === courseId) {
      setMaterialsCourseId(null);
      return;
    }
    setBusyKey(`materials:${courseId}`);
    setError("");
    try {
      const rows = await listMaterials(courseId);
      setMaterials((current) => ({ ...current, [courseId]: rows }));
      setMaterialsCourseId(courseId);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load course materials.");
    } finally {
      setBusyKey("");
    }
  }

  async function toggleQuizzes(courseId: string) {
    if (quizCourseId === courseId) {
      setQuizCourseId(null);
      return;
    }
    setBusyKey(`quizzes:${courseId}`);
    setError("");
    try {
      const rows = await listCourseQuizzes(courseId);
      setQuizzes((current) => ({ ...current, [courseId]: rows }));
      setQuizCourseId(courseId);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load course quizzes.");
    } finally {
      setBusyKey("");
    }
  }

  async function handleStartQuiz(quiz: Quiz) {
    setBusyKey(`attempt:${quiz.id}`);
    setError("");
    setResult(null);
    try {
      const attempt = await startQuizAttempt(quiz.id);
      if (attempt.status === "submitted") {
        setActiveAttempt(null);
        setResult({
          id: attempt.id,
          status: "submitted",
          score: attempt.score ?? 0,
          total_questions: attempt.total_questions ?? attempt.questions.length,
        });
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
      setResult(saved);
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
    result,
    handleEnroll,
    setJoiningKey,
    toggleMaterials,
    toggleQuizzes,
    handleStartQuiz,
    selectAnswer,
    handleSubmitAttempt,
    handleDownload,
    closeAttempt: () => setActiveAttempt(null),
    clearMessage: () => setMessage(""),
  };
}
