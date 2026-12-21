"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getApplicationProfile } from "@/models/profile-client";
import type { ApplicationProfile } from "@/models/auth";
import { createClient } from "@/utils/supabase/client";
import { InstructorDashboard } from "@/views/instructor-dashboard";
import { StudentDashboard } from "@/views/student-dashboard";
import { InstructorCourseView } from "@/views/instructor-course-view";

export function DashboardView({ courseId }: { courseId?: string }) {
  const [profile, setProfile] = useState<ApplicationProfile | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    getApplicationProfile()
      .then(setProfile)
      .catch((cause: unknown) => {
        if (cause instanceof Error && cause.message.includes("session has expired")) router.replace("/login");
        else setError(cause instanceof Error ? cause.message : "Could not load your LMS profile.");
      })
      .finally(() => setLoading(false));
  }, [router]);

  async function handleSignOut() {
    await createClient().auth.signOut();
    router.replace("/login");
    router.refresh();
  }

  if (loading) return <p role="status" className="text-sm text-muted-foreground">Loading your dashboard…</p>;

  if (profile?.role === "instructor") {
    if (courseId) return <InstructorCourseView courseId={courseId} />;
    return <InstructorDashboard displayName={profile.display_name} onSignOut={handleSignOut} />;
  }

  if (profile?.role === "student") return <StudentDashboard profile={profile} onSignOut={handleSignOut} courseId={courseId} />;

  return <main className="min-h-svh bg-muted px-6 py-10 md:px-10"><p role="alert">{error || "Could not load your LMS profile."}</p></main>;
}
