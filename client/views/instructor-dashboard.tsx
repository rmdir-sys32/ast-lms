"use client";

import Link from "next/link";
import { useInstructorCourses } from "@/controllers/use-instructor-courses";
import { HugeiconsIcon } from "@hugeicons/react";
import { Add01Icon, Logout01Icon, MoreVerticalIcon } from "@hugeicons/core-free-icons";
import { IconAction as Button } from "@/components/icon-action";
import { Input } from "@/components/ui/input";

export function InstructorDashboard({ displayName, onSignOut }: { displayName: string; onSignOut: () => void }) {
  const { courses, loading, saving, loadError, actionError, message, handleSaveCourse } = useInstructorCourses();
  return (
    <main className="min-h-svh bg-[#f4f7ff] text-[#17223a]">
      <header className="bg-[#1a5bfa] text-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-5 px-5 py-8 sm:px-8">
          <div><p className="text-sm text-white/80">AST LMS &middot; Instructor</p><h1 className="mt-2 text-3xl font-medium">Welcome, {displayName}</h1></div>
          <Button variant="outline" onPress={onSignOut}><HugeiconsIcon icon={Logout01Icon} />Sign out</Button>
        </div>
      </header>
      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-8 sm:px-8 lg:grid-cols-[minmax(0,1fr)_340px]">
        <section aria-labelledby="courses-heading" className="min-w-0">
          <h2 id="courses-heading" className="mb-5 text-xl font-semibold">Courses</h2>
          {loading ? <p role="status">Loading courses...</p> : loadError ? <p role="alert">{loadError}</p> : courses.length === 0 ? <p>No courses yet.</p> : (
            <ul className="space-y-4">
              {courses.map((course) => (
                <li key={course.id} className="flex items-start justify-between gap-4 rounded-[15px] border border-[#d8e1f0] bg-white p-5">
                  <div className="min-w-0">
                    <Link href={`/dashboard/courses/${course.id}`} className="break-words font-semibold text-[#123b9f] underline-offset-4 hover:underline focus-visible:underline">{course.title}</Link>
                    {course.description && <p className="mt-2 break-words text-sm text-[#505b70]">{course.description}</p>}
                    <p className="mt-3 text-xs capitalize text-[#505b70]">{course.status}</p>
                  </div>
                  <details className="relative shrink-0">
                    <summary aria-label={`Course actions: ${course.title}`} className="flex size-10 cursor-pointer list-none items-center justify-center rounded-md border border-[#d8e1f0] hover:bg-[#f4f7ff] focus-visible:outline-2 focus-visible:outline-[#1a5bfa] [&::-webkit-details-marker]:hidden"><HugeiconsIcon icon={MoreVerticalIcon} className="size-5" aria-hidden="true" /></summary>
                    <div className="absolute right-0 z-10 mt-2 grid w-44 rounded-md border border-[#d8e1f0] bg-white p-1 text-sm shadow-lg">
                      <Link className="rounded px-3 py-2 hover:bg-[#f4f7ff]" href={`/dashboard/courses/${course.id}`}>Materials</Link>
                      <Link className="rounded px-3 py-2 hover:bg-[#f4f7ff]" href={`/dashboard/courses/${course.id}?tab=quizzes`}>Quizzes</Link>
                      <Link className="rounded px-3 py-2 hover:bg-[#f4f7ff]" href={`/dashboard/courses/${course.id}?tab=members`}>Members</Link>
                      <Link className="rounded px-3 py-2 hover:bg-[#f4f7ff]" href={`/dashboard/courses/${course.id}#course-settings`}>Edit course</Link>
                    </div>
                  </details>
                </li>
              ))}
            </ul>
          )}
          {actionError && <p role="alert" className="mt-4 text-red-800">{actionError}</p>}
          {message && <p role="status" className="mt-4 text-green-800">{message}</p>}
        </section>
        <section
          aria-labelledby={"create-course-heading"}
          className="h-fit rounded-[15px] border border-[#d8e1f0] bg-white p-6 shadow-[0_12px_32px_rgba(18,59,159,0.06)]"
        >
          <h2 id={"create-course-heading"} className="text-lg font-semibold tracking-[-0.02em]">
            Create a course
          </h2>

          <form  className="mt-6 grid gap-5" onSubmit={handleSaveCourse}>
            <label className="grid gap-2 text-sm font-medium" htmlFor="course-title">
              Course title
              <Input
                id="course-title"
                name="title"

                placeholder="For example, Data Structures"
                required
                maxLength={160}
                className="min-h-12 rounded-[15px] border-[#d8e1f0] bg-white"
              />
            </label>
            <label className="grid gap-2 text-sm font-medium" htmlFor="course-description">
              Description <span className="font-normal text-[#505b70]">Optional</span>
              <textarea
                id="course-description"
                name="description"

                rows={4}
                maxLength={2000}
                placeholder="What will students learn?"
                className="w-full resize-y rounded-[15px] border border-[#d8e1f0] bg-white px-3 py-3 text-sm leading-6 outline-none placeholder:text-[#737e92] focus-visible:ring-2 focus-visible:ring-[#1a5bfa]"
              />
            </label>
            <div className="flex flex-wrap gap-2">
              <Button
                type="submit"
                isDisabled={saving}
                className="h-12 min-h-12 w-12 bg-[#1a5bfa] text-white hover:bg-[#1549ce]"
              >
                <HugeiconsIcon icon={Add01Icon} aria-hidden="true" />
                {saving ? "Saving..." : "Create draft course"}
              </Button>

            </div>
          </form>
        </section>
      </div>
    </main>
  );
}
