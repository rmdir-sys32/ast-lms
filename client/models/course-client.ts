import { createClient } from "@/utils/supabase/client";

export type Course = {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  status: "draft" | "published";
  created_at: string;
};

async function getAccessToken() {
  const { data, error } = await createClient().auth.getSession();
  if (error) throw error;
  if (!data.session) throw new Error("Your session expired. Sign in again.");
  return data.session.access_token;
}

async function request<T>(path: string, init: RequestInit = {}) {
  const token = await getAccessToken();
  const response = await fetch(path, {
    ...init,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      ...init.headers,
    },
    cache: "no-store",
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.detail ?? "The course request failed.");
  return result as T;
}

export function listInstructorCourses() {
  return request<Course[]>("/api/courses/instructor");
}

export function createCourse(title: string, description: string) {
  return request<Course>("/api/courses", {
    method: "POST",
    body: JSON.stringify({ title, description }),
  });
}

export function publishCourse(courseId: string) {
  return request<Course>(`/api/courses/${courseId}/publish`, { method: "PATCH" });
}
