"use client";

import { useEffect, useState, type FormEvent } from "react";
import { generateQuizFromUpload, type GeneratedQuiz, type QuizDifficulty } from "@/models/quiz-generation-client";
import {
  deleteMaterial as removeMaterial,
  downloadMaterial as fetchMaterial,
  listMaterials,
  renameMaterial as renameMaterialRequest,
  uploadMaterial as uploadMaterialRequest,
  type Material,
} from "@/models/course-client";

const MAX_UPLOAD_BYTES = 15 * 1024 * 1024;

export function useCourseMaterials(courseId: string) {
  const [materials, setMaterials] = useState<Material[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [generateOnUpload, setGenerateOnUpload] = useState(false);
  const [questionCount, setQuestionCount] = useState(5);
  const [difficulty, setDifficulty] = useState<QuizDifficulty>("medium");
  const [generatedQuizzes, setGeneratedQuizzes] = useState<(GeneratedQuiz & { localId: string; filename: string })[]>([]);

  useEffect(() => {
    let active = true;
    listMaterials(courseId)
      .then((result) => {
        if (active) setMaterials(result);
      })
      .catch((cause: unknown) => {
        if (active) setLoadError(cause instanceof Error ? cause.message : "Could not load materials.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [courseId]);

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const file = new FormData(formElement).get("file");
    if (!(file instanceof File) || file.size === 0) {
      setError("Choose a PDF or DOCX file to upload.");
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError("The file exceeds the 15 MB upload limit.");
      return;
    }
    if (!/\.(pdf|docx)$/i.test(file.name)) {
      setError("Choose a PDF or DOCX file.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (generateOnUpload) {
        const quiz = await generateQuizFromUpload(courseId, file, questionCount, difficulty);
        setGeneratedQuizzes((current) => [...current, { ...quiz, localId: crypto.randomUUID(), filename: file.name }]);
        formElement.reset();
        setMessage("Quiz generated. Review below; this preview is not yet saved as a course quiz.");
        return;
      }
      const material = await uploadMaterialRequest(courseId, file);
      setMaterials((current) => [...current, material]);
      formElement.reset();
      setMessage(
        material.extraction_status === "ready"
          ? "File uploaded and text extracted."
          : "File uploaded, but text extraction needs attention.",
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not upload the file.");
    } finally {
      // Generation stores the material before calling AI, even if that call fails.
      if (generateOnUpload) {
        try {
          setMaterials(await listMaterials(courseId));
          setLoadError("");
        } catch {
          setLoadError("Could not refresh materials. Reload before uploading the file again.");
        }
      }
      setBusy(false);
    }
  }

  function beginRename(material: Material) {
    setRenamingId(material.id);
    setRenameValue(material.original_filename);
    setError("");
    setMessage("");
  }

  function cancelRename() {
    setRenamingId(null);
    setRenameValue("");
  }

  async function handleRename(event: FormEvent<HTMLFormElement>, materialId: string) {
    event.preventDefault();
    const originalFilename = renameValue.trim();
    if (!originalFilename) {
      setError("Enter a file name.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      const material = await renameMaterialRequest(materialId, originalFilename);
      setMaterials((current) => current.map((item) => item.id === material.id ? material : item));
      cancelRename();
      setMessage("File name updated.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not rename the file.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(material: Material) {
    if (!window.confirm(`Delete ${material.original_filename}?`)) return;

    setBusy(true);
    setError("");
    setMessage("");
    try {
      await removeMaterial(material.id);
      setMaterials((current) => current.filter((item) => item.id !== material.id));
      setMessage("File deleted.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not delete the file.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDownload(material: Material) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const blob = await fetchMaterial(material.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = material.original_filename;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not download the file.");
    } finally {
      setBusy(false);
    }
  }

  return {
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
  };
}
