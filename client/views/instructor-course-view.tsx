"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { HugeiconsIcon } from "@hugeicons/react";
import { FloppyDiskIcon, Rocket01Icon, Share01Icon, RefreshIcon } from "@hugeicons/core-free-icons";
import { useInstructorCourse } from "@/controllers/use-instructor-course";
import { IconAction } from "@/components/icon-action";
import { Input } from "@/components/ui/input";
import { CourseMaterialsPanel } from "@/views/course-materials-panel";
import { CourseRemovalButton } from "@/views/course-removal-button";
import { InstructorQuizCard } from "@/views/instructor-quiz-card";
import { Table, TableBody, TableHead, TableHeader } from "@/components/ui/table";
import type { Quiz } from "@/models/student-client";

export function InstructorCourseView({ courseId }: { courseId: string }) {
  const router = useRouter();
  const tab = useSearchParams().get("tab") ?? "materials";
  const members = tab === "members";
  const quizzesTab = tab === "quizzes";
  const { course, quizzes, loading, error, quizError, busy, message, saveCourse, publish, copyKey, roster, memberError, refreshQuizzes, refreshMembers, membersLoading } = useInstructorCourse(courseId);
  const unapprovedQuizzes = quizzes.filter((quiz) => quiz.status !== "published");
  const approvedQuizzes = quizzes.filter((quiz) => quiz.status === "published");
  if (loading) return <main className="p-6"><p role="status">Loading course…</p></main>;
  if (!course) return <main className="p-6"><Link href="/dashboard">Back to dashboard</Link><p role="alert" className="mt-4">{error}</p></main>;

  return (
    <main className="min-h-svh bg-[#f4f7ff] text-[#17223a]">
      <header className="bg-[#1a5bfa] text-white">
        <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8">
          <Link href="/dashboard" className="text-sm underline underline-offset-4">Back to dashboard</Link>
          <h1 className="mt-4 break-words text-3xl font-medium">{course.title}</h1>
          {course.description && <p className="mt-3 break-words text-white/85">{course.description}</p>}
          <p className="mt-3 text-sm capitalize">{course.status}</p>
        </div>
      </header>
      <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8">
        <details id="course-settings" className="mb-6 rounded-[15px] border border-[#d8e1f0] bg-white p-5">
          <summary className="cursor-pointer font-semibold">Course settings</summary>
          <form onSubmit={saveCourse} className="mt-5 grid gap-4">
            <label className="grid gap-2 text-sm">Course title<Input name="title" defaultValue={course.title} required maxLength={160} disabled={busy} /></label>
            <label className="grid gap-2 text-sm">Description<textarea name="description" defaultValue={course.description} maxLength={2000} rows={3} disabled={busy} className="rounded-md border border-[#d8e1f0] p-3" /></label>
            <div className="flex flex-wrap items-center gap-3">
              <IconAction type="submit" isDisabled={busy}><HugeiconsIcon icon={FloppyDiskIcon} />Save changes</IconAction>
              {course.status === "draft" && <IconAction type="button" isDisabled={busy} onPress={() => void publish()}><HugeiconsIcon icon={Rocket01Icon} />Publish course</IconAction>}
              <CourseRemovalButton courseId={course.id} courseTitle={course.title} instructor returnTo="/dashboard" />
              <IconAction type="button" variant="outline" onPress={() => void copyKey()}><HugeiconsIcon icon={Share01Icon} />Copy joining key</IconAction>
              <span className="text-sm">Joining key: <code className="select-all break-all">{course.passkey}</code></span>
            </div>
          </form>
        </details>
        {error && <p role="alert" className="mb-4 text-red-800">{error}</p>}
        {message && <p role="status" className="mb-4 text-green-800">{message}</p>}
        <nav aria-label="Course sections" className="flex flex-wrap gap-2 border-b border-[#d8e1f0] pb-3">
          <Link href={`/dashboard/courses/${courseId}`} aria-current={!members && !quizzesTab ? "page" : undefined} className={`rounded-md px-4 py-2 text-sm ${!members && !quizzesTab ? "bg-[#1a5bfa] text-white" : "bg-white"}`}>Materials</Link>
          <Link href={`/dashboard/courses/${courseId}?tab=quizzes`} aria-current={quizzesTab ? "page" : undefined} className={`rounded-md px-4 py-2 text-sm ${quizzesTab ? "bg-[#1a5bfa] text-white" : "bg-white"}`}>Quizzes ({quizzes.length})</Link>
          <Link href={`/dashboard/courses/${courseId}?tab=members`} aria-current={members ? "page" : undefined} className={`rounded-md px-4 py-2 text-sm ${members ? "bg-[#1a5bfa] text-white" : "bg-white"}`}>Members{roster ? ` (${roster.count})` : ""}</Link>
        </nav>
        <div hidden={!members} className="mt-6 rounded-[15px] border border-[#d8e1f0] bg-white p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-lg font-semibold">Members</h2>
            <IconAction variant="outline" aria-label="Refresh members" isDisabled={membersLoading} onPress={() => void refreshMembers()}><HugeiconsIcon icon={RefreshIcon} /></IconAction>
          </div>
          {membersLoading && <p role="status" className="mt-3 text-sm">Refreshing members...</p>}
          {memberError ? <p role="alert" className="mt-3 text-sm text-red-800">{memberError}</p> : roster && roster.count === 0 ? <p className="mt-3 text-sm text-[#505b70]">No members yet.</p> : roster && <ul className="mt-4 divide-y divide-[#d8e1f0]">{roster.members.map((member) => <li key={member.student_id} className="flex flex-wrap justify-between gap-3 py-3"><div className="min-w-0"><p className="font-medium">{member.display_name}</p></div><time className="text-sm text-[#505b70]" dateTime={member.enrolled_at}>Joined {new Date(member.enrolled_at).toLocaleDateString()}</time></li>)}</ul>}
        </div>
        <div hidden={members || quizzesTab}>
          <CourseMaterialsPanel course={course} onQuizGenerated={() => { void refreshQuizzes(); router.push(`/dashboard/courses/${courseId}?tab=quizzes`); }} />
        </div>
        <div hidden={!quizzesTab}>
          <div className="mt-6 space-y-8">
            {quizError && <p role="alert" className="text-red-800">{quizError}</p>}
            {!quizError && quizzes.length === 0 && <p className="rounded-[15px] border border-[#d8e1f0] bg-white p-5 text-sm text-[#505b70]">No quizzes have been created yet.</p>}
            <QuizTable title="Unapproved Quizzes" quizzes={unapprovedQuizzes} onUpdated={refreshQuizzes} />
            <QuizTable title="Approved Quizzes" quizzes={approvedQuizzes} onUpdated={refreshQuizzes} />
          </div>
        </div>
      </div>
    </main>
  );
}

function QuizTable({ title, quizzes, onUpdated }: { title: string; quizzes: Quiz[]; onUpdated: () => Promise<void> }) {
  return (
    <section className="rounded-[15px] border border-[#d8e1f0] bg-white p-5" aria-label={title}>
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <h2 className="text-lg font-semibold">{title}</h2>
        <span className="text-sm text-[#505b70]">{quizzes.length}</span>
      </div>
      {quizzes.length === 0 ? <p className="py-3 text-sm text-[#505b70]">No quizzes in this section.</p> : (
        <Table aria-label={title}>
          <TableHeader>
            <TableHead isRowHeader>Quiz</TableHead>
            <TableHead>Time limit</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableHeader>
          <TableBody>{quizzes.map((quiz) => <InstructorQuizCard key={quiz.id} quiz={quiz} onUpdated={onUpdated} />)}</TableBody>
        </Table>
      )}
    </section>
  );
}
