"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { listInstructorCourses, publishCourse, updateCourse, type InstructorCourse } from "@/models/course-client";
import { listCourseQuizzes, type Quiz } from "@/models/student-client";
import { listCourseMembers, type CourseRoster } from "@/models/instructor-course-client";

export function useInstructorCourse(courseId: string) {
  const [course, setCourse] = useState<InstructorCourse | null>(null);
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [quizError, setQuizError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [roster, setRoster] = useState<CourseRoster | null>(null);
  const [memberError, setMemberError] = useState("");
  const [membersLoading, setMembersLoading] = useState(false);

  async function refreshMembers() {
    setMembersLoading(true); setMemberError("");
    try { setRoster(await listCourseMembers(courseId)); }
    catch (cause) { setMemberError(cause instanceof Error ? cause.message : "Could not load members."); }
    finally { setMembersLoading(false); }
  }

  const refreshQuizzes = useCallback(async () => {
    try { setQuizzes(await listCourseQuizzes(courseId)); setQuizError(""); }
    catch (cause) { setQuizError(cause instanceof Error ? cause.message : "Could not load quizzes."); }
  }, [courseId]);

  useEffect(() => {
    let active = true;
    listInstructorCourses().then(async (courses) => {
      const ownedCourse = courses.find((item) => item.id === courseId);
      if (!ownedCourse) throw new Error("Course not found or you do not have instructor access.");
      if (!active) return;
      setCourse(ownedCourse);
      const results = await Promise.allSettled([listCourseQuizzes(courseId), listCourseMembers(courseId)]);
      if (!active) return;
      const [quizResult, memberResult] = results;
      if (quizResult.status === "fulfilled") setQuizzes(quizResult.value);
      else setQuizError(quizResult.reason instanceof Error ? quizResult.reason.message : "Could not load quizzes.");
      if (memberResult.status === "fulfilled") setRoster(memberResult.value);
      else setMemberError(memberResult.reason instanceof Error ? memberResult.reason.message : "Could not load members.");
    }).catch((cause) => {
      if (active) setError(cause instanceof Error ? cause.message : "Could not load course.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId]);

  async function saveCourse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const title = String(form.get("title") ?? "").trim();
    if (!title) return;
    setBusy(true); setError(""); setMessage("");
    try {
      setCourse(await updateCourse(courseId, title, String(form.get("description") ?? "").trim()));
      setMessage("Course saved.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save course."); }
    finally { setBusy(false); }
  }

  async function publish() {
    setBusy(true); setError(""); setMessage("");
    try { setCourse(await publishCourse(courseId)); setMessage("Course published."); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not publish course."); }
    finally { setBusy(false); }
  }

  async function copyKey() {
    if (!course) return;
    try { await navigator.clipboard.writeText(course.passkey); setMessage("Joining key copied."); }
    catch { setError("Could not copy joining key. Select and copy it manually."); }
  }

  return { course, quizzes, loading, error, quizError, busy, message, saveCourse, publish, copyKey, roster, memberError, refreshQuizzes, refreshMembers, membersLoading };
}
