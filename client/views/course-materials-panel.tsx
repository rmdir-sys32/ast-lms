"use client";

import { useCourseMaterials } from "@/controllers/use-course-materials";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Cancel01Icon,
  Delete02Icon,
  Download01Icon,
  Edit02Icon,
  FloppyDiskIcon,
  Upload01Icon,
} from "@hugeicons/core-free-icons";
import type { Course } from "@/models/course-client";
import { IconAction as Button } from "@/components/icon-action";
import { Input } from "@/components/ui/input";
import { GeneratedQuizPreview } from "@/views/generated-quiz-preview";
import type { QuizDifficulty } from "@/models/quiz-generation-client";

export function CourseMaterialsPanel({
  course,
  onClose,
}: {
  course: Course;
  onClose: () => void;
}) {
  const {
    generateOnUpload, setGenerateOnUpload,
    questionCount, setQuestionCount,
    difficulty, setDifficulty,
    generatedQuizzes,
    materials,
    loading,
    busy,
    loadError,
    error,
    message,
    renamingId,
    renameValue,
    setRenameValue,
    handleUpload,
    beginRename,
    cancelRename,
    handleRename,
    handleDelete,
    handleDownload,
  } = useCourseMaterials(course.id);

  return (
    <section
      aria-labelledby="materials-heading"
      className="mt-6 rounded-[15px] border border-[#d8e1f0] bg-white p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <h3 id="materials-heading" className="text-lg font-semibold">
          Course materials
        </h3>
        <Button variant="outline" onPress={onClose}>
          <HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />
          Close materials
        </Button>
      </div>

      <form onSubmit={handleUpload} className="mt-5 grid gap-4 rounded-[15px] bg-[#f4f7ff] p-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
        <label htmlFor="material-file" className="grid gap-2 text-sm font-medium">
          Add a PDF or DOCX file
          <Input
            id="material-file"
            name="file"
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            required
            disabled={busy}
            className="min-h-12 rounded-[15px] border-[#d8e1f0] bg-white file:mr-3 file:rounded-lg file:px-2"
          />
          
        </label>
        <Button
          type="submit"
          isDisabled={busy}
          aria-label={busy ? (generateOnUpload ? "Extracting text and generating quiz" : "Uploading material") : (generateOnUpload ? "Upload and generate quiz" : "Upload material")}
          className="mt-7 h-12 w-12 bg-[#1a5bfa] text-white hover:bg-[#1549ce]"
        >
          <HugeiconsIcon icon={Upload01Icon} aria-hidden="true" />
          {busy ? "Working..." : "Upload material"}
        </Button>
        <div className="grid gap-3 sm:col-span-2">
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={generateOnUpload} onChange={(event) => setGenerateOnUpload(event.target.checked)} disabled={busy} />
            Generate quiz from this upload
          </label>
          {generateOnUpload && (
            <div className="flex flex-wrap gap-4">
              <label className="grid gap-2 text-sm">Questions
                <Input type="number" min={1} max={20} required value={questionCount} disabled={busy} onChange={(event) => setQuestionCount(event.target.valueAsNumber)} className="w-24 bg-white" />
              </label>
              <label className="grid gap-2 text-sm">Difficulty
                <select value={difficulty} disabled={busy} onChange={(event) => setDifficulty(event.target.value as QuizDifficulty)} className="h-10 rounded-md border border-[#d8e1f0] bg-white px-3">
                  <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
                </select>
              </label>
            </div>
          )}
        </div>
      </form>
      {busy && <p role="status" className="mt-3 text-sm">{generateOnUpload ? "Uploading, extracting text, and generating questions…" : "Working…"}</p>}
      <p className="mt-2 text-sm text-[#505b70]">PDF or DOCX ? Up to 15 MB</p>

      {error && <p role="alert" className="mt-4 rounded-[15px] border border-[#e8b4b4] bg-[#fff5f5] px-4 py-3 text-sm leading-6 text-[#8b2525]">{error}</p>}
      {message && <p role="status" className="mt-4 rounded-[15px] bg-[#e6f5ee] px-4 py-3 text-sm leading-6 text-[#17633d]">{message}</p>}
      {generatedQuizzes.length > 0 && <p className="mt-4 text-sm text-[#505b70]">Generated previews are kept until you close this panel. Saving and publishing are not connected yet.</p>}
      {generatedQuizzes.map((quiz) => <GeneratedQuizPreview key={quiz.localId} quiz={quiz} filename={quiz.filename} />)}

      <div className="mt-6">
        <h4 className="font-semibold">Uploaded materials</h4>
        {loading ? (
          <p role="status" className="mt-3 text-sm text-[#505b70]">Loading materials...</p>
        ) : loadError ? (
          <p role="alert" className="mt-3 rounded-[15px] border border-[#e8b4b4] bg-[#fff5f5] px-4 py-3 text-sm leading-6 text-[#8b2525]">Materials could not be loaded: {loadError}</p>
        ) : materials.length === 0 ? (
          <p className="mt-3 rounded-[15px] border border-[#d8e1f0] px-4 py-5 text-sm leading-6 text-[#505b70]">
            No materials yet.
          </p>
        ) : (
          <ul className="mt-3 divide-y divide-[#d8e1f0] border-y border-[#d8e1f0]">
            {materials.map((material) => (
              <li key={material.id} className="grid gap-3 py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start">
                <div className="min-w-0">
                  {renamingId === material.id ? (
                    <form onSubmit={(event) => void handleRename(event, material.id)} className="flex flex-wrap gap-2">
                      <Input
                        aria-label="Material file name"
                        value={renameValue}
                        onChange={(event) => setRenameValue(event.target.value)}
                        maxLength={255}
                        required
                        className="min-h-10 min-w-48 flex-1 rounded-[15px] border-[#d8e1f0] bg-white"
                      />
                      <Button type="submit" size="sm" isDisabled={busy}>
                        <HugeiconsIcon icon={FloppyDiskIcon} aria-hidden="true" />
                        Save name
                      </Button>
                      <Button type="button" size="sm" variant="outline" isDisabled={busy} onPress={cancelRename}>
                        <HugeiconsIcon icon={Cancel01Icon} aria-hidden="true" />
                        Cancel
                      </Button>
                    </form>
                  ) : (
                    <p className="break-all font-medium">{material.original_filename}</p>
                  )}
                  <p className="mt-2 text-sm text-[#505b70]">
                    {material.extraction_status === "ready" && "Text extracted and ready"}
                    {material.extraction_status === "pending" && "Extraction pending"}
                    {material.extraction_status === "failed" && "Text extraction failed"}
                  </p>
                  {material.extraction_error && (
                    <p className="mt-1 text-sm leading-5 text-[#8b2525]">{material.extraction_error}</p>
                  )}
                </div>
                {renamingId !== material.id && (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" isDisabled={busy} onPress={() => void handleDownload(material)}>
                      <HugeiconsIcon icon={Download01Icon} aria-hidden="true" />
                      Download
                    </Button>
                    <Button size="sm" variant="outline" isDisabled={busy} onPress={() => beginRename(material)}>
                      <HugeiconsIcon icon={Edit02Icon} aria-hidden="true" />
                      Rename
                    </Button>
                    <Button size="sm" variant="destructive" isDisabled={busy} onPress={() => void handleDelete(material)}>
                      <HugeiconsIcon icon={Delete02Icon} aria-hidden="true" />
                      Delete
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
