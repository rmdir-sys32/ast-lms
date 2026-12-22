import { downloadMaterial, listMaterials, request, type Course, type Material } from "@/models/course-client";

export type Quiz = {
  id: string;
  course_id: string;
  title: string;
  duration_seconds: number;
  status: "draft" | "published";
  created_at: string;
};

export type CourseProgress = {
  course_id: string;
  course_title: string;
  published_quizzes: number;
  submitted_quizzes: number;
};

export type AttemptQuestion = {
  id: string;
  prompt: string;
  options: { id: string; text: string }[];
  selected_option_id?: string | null;
};

export type Attempt = {
  id: string;
  status: "in_progress" | "submitted" | "expired";
  started_at: string;
  expires_at: string;
  score: number | null;
  total_questions: number | null;
  questions: AttemptQuestion[];
};

export type AttemptResult = {
  id: string;
  status: "submitted";
  score: number;
  total_questions: number;
};

export function listPublishedCourses() {
  return request<Course[]>("/api/courses");
}

export function listCourseProgress() {
  return request<CourseProgress[]>("/api/student/progress");
}

export function enrollInCourse(courseId: string, passkey: string) {
  return request(`/api/courses/${courseId}/enroll`, {
    method: "POST",
    body: JSON.stringify({ passkey }),
  });
}

export function listCourseQuizzes(courseId: string) {
  return request<Quiz[]>(`/api/courses/${courseId}/quizzes`);
}

export function startQuizAttempt(quizId: string) {
  return request<Attempt>(`/api/quizzes/${quizId}/attempts`, { method: "POST" });
}

export function getQuizAttempt(attemptId: string) {
  return request<Attempt>(`/api/attempts/${attemptId}`);
}

export function submitQuizAttempt(attemptId: string, answers: { question_id: string; selected_option_id: string }[]) {
  return request<AttemptResult>(`/api/attempts/${attemptId}/submit`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export { downloadMaterial };
export { listMaterials };
export type { Course, Material };
