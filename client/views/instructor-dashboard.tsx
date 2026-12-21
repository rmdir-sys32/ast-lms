"use client";

import { useState } from "react";
import { CourseRemovalButton } from "@/views/course-removal-button";
import { useInstructorCourses } from "@/controllers/use-instructor-courses";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Add01Icon,
  Edit02Icon,
  FloppyDiskIcon,
  FolderOpenIcon,
  Logout01Icon,
  Rocket01Icon,
  Cancel01Icon,
  Share01Icon,
} from "@hugeicons/core-free-icons";
import { IconAction as Button } from "@/components/icon-action";
import { Input } from "@/components/ui/input";
import { CourseMaterialsPanel } from "@/views/course-materials-panel";
import { Tooltip, TooltipTrigger } from "@/components/ui/tooltip";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

export function InstructorDashboard({
  displayName,
  onSignOut,
}: {
  displayName: string;
  onSignOut: () => void;
}) {
  const [copiedCourseId, setCopiedCourseId] = useState<string | null>(null);
  const {
    courses,
    loading,
    saving,
    loadError,
    actionError,
    message,
    editingCourse,
    materialsCourse,
    beginEdit,
    cancelEdit,
    toggleMaterials,
    handleSaveCourse,
    handlePublish,
  } = useInstructorCourses();

  async function handleShare(courseId: string, passkey: string) {
    try {
      await navigator.clipboard.writeText(passkey);
      setCopiedCourseId(courseId);
      window.setTimeout(() => setCopiedCourseId((current) => current === courseId ? null : current), 2000);
    } catch {
      setCopiedCourseId(null);
    }
  }

  return (
    <main className="min-h-svh bg-[#f4f7ff] text-[#17223a]">
      <header className="bg-[#1a5bfa] text-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-5 px-5 py-8 sm:px-8 lg:py-10">
          <div>
            <p className="text-sm font-medium text-white/80">AST LMS · Instructor</p>
            <h1 className="mt-2 text-3xl font-medium tracking-[-0.025em] sm:text-4xl">
              Welcome, {displayName}
            </h1>
            <p className="mt-3 max-w-xl text-base leading-7 text-white/85">
              Create courses, manage materials, and publish learning content.
            </p>
          </div>
          <Button
            variant="outline"
            className="border-white/50 bg-white text-[#123b9f] hover:bg-[#eff5ff]"
            onPress={onSignOut}
          >
            <HugeiconsIcon icon={Logout01Icon} aria-hidden="true" />
            Sign out
          </Button>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-8 sm:px-8 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-10 lg:py-10">
        <section aria-labelledby="courses-heading" className="min-w-0">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 id="courses-heading" className="text-xl font-semibold tracking-[-0.02em]">
                Courses
              </h2>
              <p className="mt-1 text-sm text-[#505b70]">Your published courses and drafts.</p>
            </div>
            <p className="rounded-[15px] bg-[#bfdbfe] px-4 py-2.5 text-sm font-medium text-[#123b9f]">
              {loading ? "Loading courses" : loadError ? "Unavailable" : `${courses.length} ${courses.length === 1 ? "course" : "courses"}`}
            </p>
          </div>

          <div className="overflow-hidden rounded-[15px] border border-[#d8e1f0] bg-white">
            {loading ? (
              <div className="h-36 animate-pulse bg-[#e8efff]" role="status" aria-label="Loading courses" />
            ) : loadError ? (
              <div className="px-6 py-8 sm:px-8">
                <h3 className="font-semibold">Course list unavailable</h3>
                <p className="mt-2 max-w-lg text-sm leading-6 text-[#505b70]">
                  The course service returned an error. Try loading the dashboard again later.
                </p>
              </div>
            ) : courses.length === 0 ? (
              <div className="px-6 py-10 sm:px-8">
                <h3 className="font-semibold">No courses yet</h3>
                <p className="mt-2 max-w-lg text-sm leading-6 text-[#505b70]">
                  Create a course to get started. It will stay a draft until you publish it.
                </p>
              </div>
            ) : (
              <Table aria-label="Your courses">
                <TableHeader
                  className="bg-[#f4f7ff] [&_tr]:border-b"
                  columns={[
                    { id: "course", label: "Course" },
                    { id: "status", label: "Status" },
                    { id: "actions", label: "Course actions" },
                  ]}
                >
                  {(column) => (
                    <TableHead
                      id={column.id}
                      isRowHeader={column.id === "course"}
                      className={`h-12 text-[#505b70] ${column.id === "status" ? "w-32" : ""} ${column.id === "actions" ? "w-64 text-right" : ""}`}
                    >
                      {column.label}
                    </TableHead>
                  )}
                </TableHeader>
                <TableBody>
                  {courses.map((course) => (
                    <TableRow key={course.id}>
                      <TableCell className="min-w-48 whitespace-normal py-4">
                        <p className="font-medium text-[#17223a]">{course.title}</p>
                        {course.description && (
                          <p className="mt-1 max-w-xl text-sm leading-5 text-[#505b70]">
                            {course.description}
                          </p>
                        )}
                      </TableCell>
                      <TableCell>
                        <span className={`inline-flex rounded-full px-3 py-1 text-xs font-medium ${course.status === "published" ? "bg-[#e6f5ee] text-[#17633d]" : "bg-[#bfdbfe] text-[#123b9f]"}`}>
                          {course.status === "published" ? "Published" : "Draft"}
                        </span>
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap justify-end gap-2">
                          <CourseRemovalButton courseId={course.id} courseTitle={course.title} instructor />
                          <Button size="sm" variant="outline" isDisabled={saving} aria-label={`Edit ${course.title}`} onPress={() => beginEdit(course)}>
                            <HugeiconsIcon icon={Edit02Icon} aria-hidden="true" />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            isDisabled={saving}
                            aria-pressed={materialsCourse?.id === course.id}
                            aria-label={materialsCourse?.id === course.id ? `Close materials for ${course.title}` : `Manage materials for ${course.title}`}
                            onPress={() => toggleMaterials(course.id)}
                          >
                            <HugeiconsIcon icon={FolderOpenIcon} aria-hidden="true" />
                          </Button>
                          <TooltipTrigger delay={0}>
                            <Button
                              size="sm"
                              variant="outline"
                              isDisabled={saving}
                              aria-label={`Share joining key for ${course.title}`}
                              onPress={() => void handleShare(course.id, course.passkey)}
                            >
                              <HugeiconsIcon icon={Share01Icon} aria-hidden="true" />
                            </Button>
                            <Tooltip className="max-w-[280px] rounded-md bg-[#17223a] px-3 py-2 text-white shadow-lg">
                              <span className="grid gap-1">
                                <span className="text-xs text-white/75">Joining key</span>
                                <code className="select-all font-mono text-sm font-semibold tracking-wide">{course.passkey}</code>
                                <span className="text-xs text-white/75">{copiedCourseId === course.id ? "Copied to clipboard" : "Focus or hover to view · Click to copy"}</span>
                              </span>
                            </Tooltip>
                          </TooltipTrigger>
                          {course.status === "draft" && (
                            <Button
                              size="sm"
                              isDisabled={saving}
                              className="bg-[#1a5bfa] text-white hover:bg-[#1549ce]"
                              onPress={() => void handlePublish(course.id)}
                            >
                              <HugeiconsIcon icon={Rocket01Icon} aria-hidden="true" />
                              {saving ? "Publishing..." : "Publish"}
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </div>

          {actionError && (
            <p role="alert" className="mt-4 rounded-[15px] border border-[#e8b4b4] bg-[#fff5f5] px-4 py-3 text-sm leading-6 text-[#8b2525]">
              {actionError}
            </p>
          )}
          {message && (
            <p role="status" className="mt-4 rounded-[15px] bg-[#e6f5ee] px-4 py-3 text-sm leading-6 text-[#17633d]">
              {message}
            </p>
          )}

          {materialsCourse && (
            <CourseMaterialsPanel
              key={materialsCourse.id}
              course={materialsCourse}
              onClose={() => toggleMaterials(materialsCourse.id)}
            />
          )}
        </section>

        <section
          aria-labelledby={editingCourse ? "edit-course-heading" : "create-course-heading"}
          className="h-fit rounded-[15px] border border-[#d8e1f0] bg-white p-6 shadow-[0_12px_32px_rgba(18,59,159,0.06)]"
        >
          <h2 id={editingCourse ? "edit-course-heading" : "create-course-heading"} className="text-lg font-semibold tracking-[-0.02em]">
            {editingCourse ? "Edit course" : "Create a course"}
          </h2>
          <p className="mt-2 text-sm leading-6 text-[#505b70]">
            {editingCourse ? "Update the title or description." : "Start with a title and short description. A new course begins as a draft."}
          </p>
          <form key={editingCourse?.id ?? "new-course"} className="mt-6 grid gap-5" onSubmit={handleSaveCourse}>
            <label className="grid gap-2 text-sm font-medium" htmlFor="course-title">
              Course title
              <Input
                id="course-title"
                name="title"
                defaultValue={editingCourse?.title ?? ""}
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
                defaultValue={editingCourse?.description ?? ""}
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
                <HugeiconsIcon icon={editingCourse ? FloppyDiskIcon : Add01Icon} aria-hidden="true" />
                {saving ? "Saving..." : editingCourse ? "Save changes" : "Create draft course"}
              </Button>
              {editingCourse && (
                <Button type="button" variant="outline" isDisabled={saving} className="h-12 min-h-12" onPress={cancelEdit}>
                  <HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />
                  Cancel
                </Button>
              )}
            </div>
          </form>
        </section>
      </div>
    </main>
  );
}
