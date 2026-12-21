"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { signIn, signUp } from "@/models/auth-client";

const DEMO_PASSWORD = "admin123";
const DEMO_ROLE_EMAILS = {
  instructor: "instructor@astconsulting.in",
  student: "student@astconsulting.in",
} as const;

export function useAuthForm(mode: "login" | "signup" = "login") {
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const submitting = useRef(false);
  const router = useRouter();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;

    const form = new FormData(event.currentTarget);
    const email = String(form.get("email") ?? "").trim();
    const password = String(form.get("password") ?? "");
    setMessage("");

    if (mode === "signup" && password !== form.get("confirmPassword")) {
      setMessage("Passwords do not match.");
      return;
    }

    submitting.current = true;
    setIsSubmitting(true);
    try {
      if (mode === "login") {
        await signIn(email, password);
        router.replace("/dashboard");
      } else {
        const hasSession = await signUp(email, password, String(form.get("name") ?? "").trim());
        if (hasSession) {
          router.replace("/dashboard");
        } else {
          setMessage("Check your email to confirm your account, then sign in.");
        }
      }
      router.refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to authenticate. Please try again.");
    } finally {
      submitting.current = false;
      setIsSubmitting(false);
    }
  }

  async function handleAutoLogin(role: keyof typeof DEMO_ROLE_EMAILS = "instructor") {
    if (submitting.current) return;

    submitting.current = true;
    setMessage("");
    setIsSubmitting(true);
    try {
      await signIn(DEMO_ROLE_EMAILS[role], DEMO_PASSWORD);
      router.replace("/dashboard");
      router.refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : `Demo ${role} sign-in failed. Please try again.`);
    } finally {
      submitting.current = false;
      setIsSubmitting(false);
    }
  }

  return { message, handleSubmit, handleAutoLogin, isSubmitting };
}
