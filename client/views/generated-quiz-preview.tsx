import type { GeneratedQuiz } from "@/models/quiz-generation-client";

export function GeneratedQuizPreview({ quiz, filename }: { quiz: GeneratedQuiz; filename: string }) {
  return (
    <section className="mt-6 rounded-[15px] border border-[#d8e1f0] p-4" aria-label={`Generated quiz: ${quiz.topic}`}>
      <h4 className="font-semibold">{quiz.topic}</h4>
      <p className="mt-1 break-all text-sm text-[#505b70]">{filename} · Unsaved preview</p>
      <ol className="mt-4 space-y-6">
        {quiz.questions.map((question, index) => (
          <li key={index}>
            <p className="font-medium">{index + 1}. {question.question}</p>
            <ol className="mt-2 list-inside list-[upper-alpha] space-y-1 text-sm">
              {question.options.map((option, optionIndex) => (
                <li key={optionIndex}>{option}{optionIndex === question.correct_option_index ? " — Correct answer" : ""}</li>
              ))}
            </ol>
            <p className="mt-2 text-sm text-[#505b70]">{question.explanation}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
