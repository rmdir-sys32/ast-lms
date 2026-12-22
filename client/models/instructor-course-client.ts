import { request } from "@/models/course-client";

export type CourseRoster = {
  count: number;
  members: { student_id: string; display_name: string; enrolled_at: string }[];
};

export function listCourseMembers(courseId: string) {
  return request<CourseRoster>(`/api/courses/${courseId}/members`);
}

export type EditorQuestion = {
  id: string;
  prompt: string;
  options: { id: string; text: string }[];
  correct_option_id: string;
  source_excerpt: string;
  approved: boolean;
};

export function listQuizQuestions(quizId: string) {
  return request<EditorQuestion[]>(`/api/quizzes/${quizId}/questions`);
}

export function setQuestionApproval(questionId: string, approved: boolean) {
  return request<EditorQuestion>(`/api/questions/${questionId}/approval`, { method: "PATCH", body: JSON.stringify({ approved }) });
}

export function publishQuiz(quizId: string) {
  return request<import("@/models/student-client").Quiz>(`/api/quizzes/${quizId}/publish`, { method: "PATCH" });
}

export function deleteQuiz(quizId: string) {
  return request<void>(`/api/quizzes/${quizId}`, { method: "DELETE" });
}
