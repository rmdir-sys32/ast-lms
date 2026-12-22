import { request } from "@/models/course-client";

export type QuizDifficulty = "easy" | "medium" | "hard";
export type GeneratedQuiz = {
  quiz_id: string;
  material_id: string;
  topic: string;
  questions: {
    question: string;
    options: string[];
    correct_option_index: number;
    explanation: string;
    source_excerpt: string;
    difficulty: QuizDifficulty;
  }[];
};

export function generateQuizFromUpload(courseId: string, file: File, count: number, difficulty: QuizDifficulty, key: string) {
  const body = new FormData();
  body.set("course_id", courseId);
  body.set("file", file);
  body.set("num_questions", String(count));
  body.set("difficulty", difficulty);
  return request<GeneratedQuiz>("/api/v1/quizzes/generate", { method: "POST", body, headers: { "Idempotency-Key": key } });
}

export function generateQuizFromMaterial(courseId: string, materialId: string, count: number, difficulty: QuizDifficulty, key: string) {
  const body = new FormData();
  body.set("course_id", courseId);
  body.set("material_id", materialId);
  body.set("num_questions", String(count));
  body.set("difficulty", difficulty);
  return request<GeneratedQuiz>("/api/v1/quizzes/generate", { method: "POST", body, headers: { "Idempotency-Key": key } });
}

export function setGeneratedQuizDuration(quizId: string, durationSeconds: number) {
  return request(`/api/quizzes/${quizId}`, { method: "PATCH", body: JSON.stringify({ duration_seconds: durationSeconds }) });
}
