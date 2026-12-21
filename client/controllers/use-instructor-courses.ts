"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  createCourse,
  listInstructorCourses,
  publishCourse,
  type Course,
} from "@/models/course-client";

export function useInstructorCourses() {
  const [courses, setCourses] = useState<Course[]>([]);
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
if (active) setLoadError(cause instanceof Error ? cause.message : "Could not load courses.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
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
      setMessage("Course created as a draft. Publish it when it is ready for students.");
    } catch (cause) {
setActionError(cause instanceof Error ? cause.message : "Could not create the course.");
    } finally {
      setSaving(false);
    }
  }

  async function handlePublish(courseId: string) {
    setSaving(true);
setActionError("");
    try {
      const course = await publishCourse(courseId);
      setCourses((current) => current.map((item) => item.id === course.id ? course : item));
      setMessage("Course published and available in the catalog.");
    } catch (cause) {
setActionError(cause instanceof Error ? cause.message : "Could not publish the course.");
    } finally {
      setSaving(false);
    }
  }

return { courses, loading, saving, loadError, actionError, message, handleCreate, handlePublish };
}
