import { createClient } from "@/utils/supabase/client";

export type Course = {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  status: "draft" | "published";
  created_at: string;
};

export type InstructorCourse = Course & { passkey: string };

export type Material = {
  id: string;
  course_id: string;
  original_filename: string;
  extraction_status: "pending" | "ready" | "failed";
  extraction_error: string | null;
  created_at: string;
};

async function getAccessToken() {
  const { data, error } = await createClient().auth.getSession();
  if (error) throw error;
  if (!data.session) throw new Error("Your session expired. Sign in again.");
  return data.session.access_token;
}

export async function request<T>(path: string, init: RequestInit = {}) {
  const token = await getAccessToken();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (response.status === 204) return undefined as T;
  const body = await response.text();
  let result: unknown = {};
  try { result = body ? JSON.parse(body) as unknown : {}; } catch { result = body; }
  if (!response.ok) {
    const detail = result && typeof result === "object" && "detail" in result ? result.detail : result;
    const message = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((item) => typeof item === "object" && item && "msg" in item ? String(item.msg) : String(item)).join("; ") : "The course request failed.";
    throw new Error(message || `The course request failed (${response.status}).`);
  }
  return result as T;
}

export function listInstructorCourses() {
  return request<InstructorCourse[]>("/api/courses/instructor");
}

export function createCourse(title: string, description: string) {
  return request<InstructorCourse>("/api/courses", {
    method: "POST",
    body: JSON.stringify({ title, description }),
  });
}

export function publishCourse(courseId: string) {
  return request<InstructorCourse>(`/api/courses/${courseId}/publish`, { method: "PATCH" });
}

export function updateCourse(courseId: string, title: string, description: string) {
  return request<InstructorCourse>(`/api/courses/${courseId}`, {
    method: "PATCH",
    body: JSON.stringify({ title, description }),
  });
}

export function listMaterials(courseId: string) {
  return request<Material[]>(`/api/courses/${courseId}/materials`);
}

export function uploadMaterial(courseId: string, file: File) {
  const formData = new FormData();
  formData.set("file", file);
  return request<Material>(`/api/courses/${courseId}/materials`, {
    method: "POST",
    body: formData,
  });
}

export function renameMaterial(materialId: string, originalFilename: string) {
  return request<Material>(`/api/materials/${materialId}`, {
    method: "PATCH",
    body: JSON.stringify({ original_filename: originalFilename }),
  });
}

export async function downloadMaterial(materialId: string) {
  const token = await getAccessToken();
  const response = await fetch(`/api/materials/${materialId}/download`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(result.detail ?? "The material download failed.");
  }
  return response.blob();
}

export function deleteMaterial(materialId: string) {
  return request<void>(`/api/materials/${materialId}`, { method: "DELETE" });
}
