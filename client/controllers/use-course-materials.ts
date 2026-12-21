"use client";

import { useEffect, useState, type FormEvent } from "react";
import { generateQuizFromUpload, generateQuizFromMaterial, type QuizDifficulty } from "@/models/quiz-generation-client";
import {
  deleteMaterial as removeMaterial,
  downloadMaterial as fetchMaterial,
  listMaterials,
  renameMaterial as renameMaterialRequest,
  uploadMaterial as uploadMaterialRequest,
  type Material,
} from "@/models/course-client";

const MAX_UPLOAD_BYTES = 15 * 1024 * 1024;

export function useCourseMaterials(courseId: string, onQuizGenerated?: () => void) {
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
  const [uploadOpen, setUploadOpen] = useState(false);
  const [generationMaterial, setGenerationMaterial] = useState<Material | null>(null);

  function openUpload() {
    setGenerationMaterial(null); setGenerateOnUpload(false); setError(""); setMessage(""); setUploadOpen(true);
  }

  function openGeneration(material: Material) {
    setGenerationMaterial(material); setGenerateOnUpload(true); setError(""); setMessage(""); setUploadOpen(true);
  }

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
    if (!generationMaterial && (!(file instanceof File) || file.size === 0)) {
      setError("Choose a PDF or DOCX file to upload.");
      return;
    }
    if (file instanceof File && file.size > MAX_UPLOAD_BYTES) {
      setError("The file exceeds the 15 MB upload limit.");
      return;
    }
    if (file instanceof File && !/\.(pdf|docx)$/i.test(file.name)) {
      setError("Choose a PDF or DOCX file.");
      return;
    }
    if (generateOnUpload && (!Number.isInteger(questionCount) || questionCount < 1 || questionCount > 20)) {
      setError("Choose between 1 and 20 questions.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (generateOnUpload) {
        if (generationMaterial) {
          await generateQuizFromMaterial(courseId, generationMaterial.id, questionCount, difficulty);
        } else if (file instanceof File) {
          await generateQuizFromUpload(courseId, file, questionCount, difficulty);
        }
        onQuizGenerated?.();
        formElement.reset();
        setUploadOpen(false);
        setMessage("New quiz draft saved. Open Quizzes to review it.");
        return;
      }
      if (!(file instanceof File)) return;
      const material = await uploadMaterialRequest(courseId, file);
      setMaterials((current) => [...current, material]);
      formElement.reset();
      setUploadOpen(false);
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
    uploadOpen, setUploadOpen,
    generationMaterial, openUpload, openGeneration,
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
