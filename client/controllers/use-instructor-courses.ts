"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  createCourse,
  listInstructorCourses,
  type InstructorCourse,
} from "@/models/course-client";

export function useInstructorCourses() {
  const [courses, setCourses] = useState<InstructorCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    listInstructorCourses()
      .then((result) => {
        if (active) setCourses(result);
      })
      .catch((cause: unknown) => {
        if (active) {
          setLoadError(cause instanceof Error ? cause.message : "Could not load courses.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  async function handleSaveCourse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const title = String(form.get("title") ?? "").trim();
    const description = String(form.get("description") ?? "").trim();
    if (!title) return;

    setSaving(true);
    setActionError("");
    setMessage("");
    try {
      const course = await createCourse(title, description);
      setCourses((current) => [course, ...current]);
      formElement.reset();
      setMessage("Course created as a draft.");
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : "Could not save the course.");
    } finally {
      setSaving(false);
    }
  }

  return {
    courses,
    loading,
    saving,
    loadError,
    actionError,
    message,
    handleSaveCourse,
  };
}
