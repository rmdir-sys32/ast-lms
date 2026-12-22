"use client";

import { HugeiconsIcon } from "@hugeicons/react";
import { BookOpen01Icon, CheckmarkCircle02Icon, Cancel01Icon, Delete02Icon, Rocket01Icon } from "@hugeicons/core-free-icons";
import { IconAction } from "@/components/icon-action";
import { AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogTitle } from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { TableCell, TableRow } from "@/components/ui/table";
import { useQuizReview } from "@/controllers/use-quiz-review";
import type { Quiz } from "@/models/student-client";

export function InstructorQuizCard({ quiz, onUpdated }: { quiz: Quiz; onUpdated?: () => void | Promise<void> }) {
  const { questions, open, loading, error, busy, message, published, canPublish, deleteOpen, setDeleteOpen, toggle, approve, approveAll, publish, removeQuiz } = useQuizReview(quiz.id, onUpdated);
  const approvedCount = questions?.filter((question) => question.approved).length ?? 0;
  const readOnly = quiz.status === "published" || published;

  return (
    <TableRow id={quiz.id} className="align-top">
      <TableCell className="min-w-[260px] whitespace-normal">
        <h3 className="break-words font-medium">{quiz.title}</h3>
        <div id={`quiz-${quiz.id}`} hidden={!open} className="mt-4 min-w-[240px]">
          {loading && <p role="status" className="text-sm">Loading questions…</p>}
          {error && <p role="alert" className="text-sm text-red-800">{error} Close and reopen to retry.</p>}
          {message && <p role="status" className="text-sm text-green-800">{message}</p>}
          {questions?.length === 0 && <p className="text-sm">No questions yet.</p>}
          {!readOnly && !!questions?.length && <div className="mt-4 flex flex-wrap items-center gap-3">
            <p className="text-sm text-[#505b70]">{approvedCount} of {questions.length} questions approved</p>
            <IconAction variant="outline" aria-label="Approve all questions" isDisabled={busy || canPublish} onPress={() => void approveAll()}><HugeiconsIcon icon={CheckmarkCircle02Icon} aria-hidden="true" /></IconAction>
          </div>}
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
      </TableCell>
      <TableCell className="whitespace-nowrap text-[#505b70]">{Math.ceil(quiz.duration_seconds / 60)} min</TableCell>
      <TableCell>
        <span className={`whitespace-nowrap rounded-md px-2 py-1 text-xs ${readOnly ? "bg-[#e6f5ee] text-[#17633d]" : "bg-[#f4f7ff] text-[#505b70]"}`}>
          {readOnly ? "Published" : questions ? canPublish ? "Ready to publish" : `Unapproved (${approvedCount}/${questions.length})` : "Review required"}
        </span>
      </TableCell>
      <TableCell className="text-right">
        <div className="flex justify-end gap-2">
          <IconAction variant="outline" aria-label={open ? "Close quiz questions" : "Review quiz questions"} aria-expanded={open} aria-controls={`quiz-${quiz.id}`} isDisabled={loading || busy} onPress={() => void toggle()}><HugeiconsIcon icon={BookOpen01Icon} /></IconAction>
          <IconAction variant="destructive" aria-label={`Delete quiz ${quiz.title}`} isDisabled={busy} onPress={() => setDeleteOpen(true)}><HugeiconsIcon icon={Delete02Icon} /></IconAction>
        </div>
        <AlertDialogContent isOpen={deleteOpen} onOpenChange={(value) => { if (!busy) setDeleteOpen(value); }}>
          <AlertDialogTitle>Delete this quiz?</AlertDialogTitle>
          <AlertDialogDescription>“{quiz.title}” and its questions and attempt records will be permanently deleted. This cannot be undone.</AlertDialogDescription>
          {error && <p role="alert" className="text-sm text-red-800">{error}</p>}
          <AlertDialogFooter>
            <Button variant="outline" autoFocus isDisabled={busy} onPress={() => setDeleteOpen(false)}>Cancel</Button>
            <Button variant="destructive" isDisabled={busy} onPress={() => void removeQuiz()}>{busy ? "Deleting…" : "Delete quiz"}</Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </TableCell>
    </TableRow>
  );
}
