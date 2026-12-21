"use client";

import { useState } from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import { Delete02Icon, Logout01Icon } from "@hugeicons/core-free-icons";
import { request } from "@/models/course-client";
import { Button } from "@/components/ui/button";
import { IconAction } from "@/components/icon-action";
import { AlertDialogContent, AlertDialogTitle, AlertDialogDescription, AlertDialogFooter } from "@/components/ui/alert-dialog";

export function CourseRemovalButton({ courseId, courseTitle, instructor = false, returnTo }: { courseId: string; courseTitle: string; instructor?: boolean; returnTo?: string }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const action = instructor ? "Delete course" : "Leave course";

  async function confirm() {
    setBusy(true);
    setError("");
    try {
      await request(`/api/courses/${courseId}${instructor ? "" : "/enrollment"}`, { method: "DELETE" });
      if (returnTo) window.location.assign(returnTo);
      else window.location.reload();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not complete this action. Try again.");
      setBusy(false);
    }
  }

  return <>
    <IconAction size="sm" variant="destructive" aria-label={`${action}: ${courseTitle}`} onPress={() => { setError(""); setOpen(true); }}>
      <HugeiconsIcon icon={instructor ? Delete02Icon : Logout01Icon} aria-hidden="true" />{action}
    </IconAction>
      <AlertDialogContent isOpen={open} onOpenChange={(value) => { if (!busy) setOpen(value); }}>
        <AlertDialogTitle>{instructor ? "Delete course permanently?" : "Leave course?"}</AlertDialogTitle>
        <AlertDialogDescription>{instructor
          ? `Deleting “${courseTitle}” permanently removes its materials, quizzes, enrollments, attempts, and answers for everyone. This cannot be undone.`
          : `Leaving “${courseTitle}” removes your access to its materials and quizzes until you rejoin. Your quiz history is preserved. You can rejoin using the valid joining key from your instructor.`}</AlertDialogDescription>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <AlertDialogFooter>
          <Button variant="outline" autoFocus isDisabled={busy} onPress={() => setOpen(false)}>Cancel</Button>
          <Button variant="destructive" isDisabled={busy} onPress={() => void confirm()}>{busy ? "Working…" : action}</Button>
        </AlertDialogFooter>
      </AlertDialogContent>
  </>;
}
