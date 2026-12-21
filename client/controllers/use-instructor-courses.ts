"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  createCourse,
  listInstructorCourses,
  publishCourse,
  updateCourse,
  type InstructorCourse,
} from "@/models/course-client";

export function useInstructorCourses() {
  const [courses, setCourses] = useState<InstructorCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [message, setMessage] = useState("");
  const [editingCourse, setEditingCourse] = useState<InstructorCourse | null>(null);
  const [materialsCourseId, setMaterialsCourseId] = useState<string | null>(null);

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

  function beginEdit(course: InstructorCourse) {
    setEditingCourse(course);
    setActionError("");
    setMessage("");
  }

  function cancelEdit() {
    setEditingCourse(null);
  }

  function toggleMaterials(courseId: string) {
    setMaterialsCourseId((current) => current === courseId ? null : courseId);
  }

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
      const course = editingCourse
        ? await updateCourse(editingCourse.id, title, description)
        : await createCourse(title, description);
      setCourses((current) => {
        const exists = current.some((item) => item.id === course.id);
        return exists
          ? current.map((item) => item.id === course.id ? course : item)
          : [course, ...current];
      });
      formElement.reset();
      setEditingCourse(null);
      setMessage(editingCourse ? "Course details saved." : "Course created as a draft.");
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : "Could not save the course.");
    } finally {
      setSaving(false);
    }
  }

  async function handlePublish(courseId: string) {
    setSaving(true);
    setActionError("");
    setMessage("");
    try {
      const course = await publishCourse(courseId);
      setCourses((current) => current.map((item) => item.id === course.id ? course : item));
      setMessage("Course published and available to enrolled students.");
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : "Could not publish the course.");
    } finally {
      setSaving(false);
    }
  }

  const materialsCourse = courses.find((course) => course.id === materialsCourseId) ?? null;

  return {
    courses,
    loading,
    saving,
    loadError,
    actionError,
    message,
    editingCourse,
    materialsCourse,
    beginEdit,
    cancelEdit,
    toggleMaterials,
    handleSaveCourse,
    handlePublish,
  };
}
