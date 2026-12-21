"use client";

import { HugeiconsIcon } from "@hugeicons/react";
import { BookOpen01Icon, CheckmarkCircle02Icon, Cancel01Icon, Rocket01Icon } from "@hugeicons/core-free-icons";
import { IconAction } from "@/components/icon-action";
import { useQuizReview } from "@/controllers/use-quiz-review";
import type { Quiz } from "@/models/student-client";

export function InstructorQuizCard({ quiz, onUpdated }: { quiz: Quiz; onUpdated?: () => void | Promise<void> }) {
  const { questions, open, loading, error, busy, message, published, canPublish, toggle, approve, publish } = useQuizReview(quiz.id, onUpdated);
  const readOnly = quiz.status === "published" || published;
  return (
    <li className="py-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0"><h3 className="break-words font-medium">{quiz.title}</h3><p className="mt-1 text-sm capitalize text-[#505b70]">{quiz.status} · {Math.ceil(quiz.duration_seconds / 60)} min</p></div>
        <IconAction variant="outline" aria-label={open ? "Close quiz questions" : "Review quiz questions"} aria-expanded={open} aria-controls={`quiz-${quiz.id}`} isDisabled={loading || busy} onPress={() => void toggle()}><HugeiconsIcon icon={BookOpen01Icon} /></IconAction>
      </div>
      <div id={`quiz-${quiz.id}`} hidden={!open}>
        {loading && <p role="status" className="mt-3 text-sm">Loading questions…</p>}
        {error && <p role="alert" className="mt-3 text-sm text-red-800">{error} Close and reopen to retry.</p>}
        {message && <p role="status" className="mt-3 text-sm text-green-800">{message}</p>}
        {questions?.length === 0 && <p className="mt-3 text-sm">No questions yet.</p>}
        <ol className="mt-4 space-y-5">{questions?.map((question, index) => (
          <li key={question.id} className="border-t border-[#d8e1f0] pt-4">
            <p className="font-medium">{index + 1}. {question.prompt}</p>
            <ol className="mt-2 list-inside list-[upper-alpha] space-y-1 text-sm">{question.options.map((option) => <li key={option.id}>{option.text}{option.id === question.correct_option_id ? " — Correct answer" : ""}</li>)}</ol>
            <blockquote className="mt-3 rounded-md bg-[#f4f7ff] p-3 text-sm text-[#505b70]">{question.source_excerpt}</blockquote>
            <div className="mt-3 flex items-center gap-3">
              <p className="text-xs text-[#505b70]">{question.approved ? "Approved" : "Awaiting approval"}</p>
              {!readOnly && <IconAction variant="outline" aria-label={question.approved ? `Remove approval for question ${index + 1}` : `Approve question ${index + 1}`} isDisabled={busy} onPress={() => void approve(question)}><HugeiconsIcon icon={question.approved ? Cancel01Icon : CheckmarkCircle02Icon} aria-hidden="true" /></IconAction>}
            </div>
          </li>
        ))}</ol>
        {!readOnly && questions && <div className="mt-5 flex items-center gap-3 border-t border-[#d8e1f0] pt-4">
          <IconAction aria-label="Publish quiz" isDisabled={busy || !canPublish} onPress={() => void publish()}><HugeiconsIcon icon={Rocket01Icon} aria-hidden="true" /></IconAction>
          {!canPublish && <p className="text-sm text-[#505b70]">Approve every question before publishing.</p>}
        </div>}
      </div>
    </li>
  );
}
