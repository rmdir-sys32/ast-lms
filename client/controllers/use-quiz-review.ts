"use client";

import { useState } from "react";
import { deleteQuiz, listQuizQuestions, setQuestionApproval, publishQuiz, type EditorQuestion } from "@/models/instructor-course-client";

export function useQuizReview(quizId: string, onUpdated?: () => void | Promise<void>) {
  const [questions, setQuestions] = useState<EditorQuestion[] | null>(null);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [published, setPublished] = useState(false);
  const [message, setMessage] = useState("");
  const [deleteOpen, setDeleteOpen] = useState(false);

  async function toggle() {
    if (open) { setOpen(false); return; }
    setOpen(true);
    if (questions) return;
    setLoading(true); setError("");
    try { setQuestions(await listQuizQuestions(quizId)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load questions."); }
    finally { setLoading(false); }
  }

  async function approve(question: EditorQuestion) {
    setBusy(true); setError(""); setMessage("");
    try {
      const updated = await setQuestionApproval(question.id, !question.approved);
      setQuestions((current) => current?.map((item) => item.id === updated.id ? updated : item) ?? null);
      setMessage(updated.approved ? "Question approved." : "Approval removed.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not update approval."); }
    finally { setBusy(false); }
  }

  async function approveAll() {
    if (!questions || busy || published) return;
    setBusy(true); setError(""); setMessage("");
    try {
      for (const question of questions.filter((item) => !item.approved)) {
        const updated = await setQuestionApproval(question.id, true);
        setQuestions((current) => current?.map((item) => item.id === updated.id ? updated : item) ?? null);
      }
      setMessage("All questions approved.");
    } catch (cause) {
      setError(`${cause instanceof Error ? cause.message : "Approval failed."} Earlier approvals are saved; retry to approve remaining questions.`);
    } finally { setBusy(false); }
  }

  const canPublish = !!questions?.length && questions.every((question) => question.approved);
  async function publish() {
    if (!canPublish || busy) return;
    setBusy(true); setError(""); setMessage("");
    try {
      await publishQuiz(quizId);
      setPublished(true);
      setMessage("Quiz published.");
      try { await onUpdated?.(); }
      catch { setError("Quiz is published, but the list could not refresh. Reload to see its latest status."); }
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not publish quiz."); }
    finally { setBusy(false); }
  }

  async function removeQuiz() {
    if (busy) return;
    setBusy(true); setError("");
    try {
      await deleteQuiz(quizId);
      setDeleteOpen(false);
      await onUpdated?.();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not delete quiz.");
    } finally { setBusy(false); }
  }

  return { questions, open, loading, error, busy, message, published, canPublish, deleteOpen, setDeleteOpen, toggle, approve, approveAll, publish, removeQuiz };
}
