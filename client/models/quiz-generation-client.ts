import { request } from "@/models/course-client";

export type QuizDifficulty = "easy" | "medium" | "hard";
export type GeneratedQuiz = {
  topic: string;
  questions: {
    question: string;
    options: string[];
    correct_option_index: number;
    explanation: string;
    difficulty: QuizDifficulty;
  }[];
};

export function generateQuizFromUpload(courseId: string, file: File, count: number, difficulty: QuizDifficulty) {
  const body = new FormData();
  body.set("course_id", courseId);
  body.set("file", file);
  body.set("num_questions", String(count));
  body.set("difficulty", difficulty);
  return request<GeneratedQuiz>("/api/v1/quizzes/generate", { method: "POST", body });
}
