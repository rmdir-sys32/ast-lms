"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getApplicationProfile } from "@/models/profile-client";
import type { ApplicationProfile } from "@/models/auth";
import { createClient } from "@/utils/supabase/client";
import { Button } from "@/components/ui/button";
import { HugeiconsIcon } from "@hugeicons/react";
import { Logout01Icon } from "@hugeicons/core-free-icons";
import { InstructorDashboard } from "@/views/instructor-dashboard";

export function DashboardView() {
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
    return <InstructorDashboard displayName={profile.display_name} onSignOut={handleSignOut} />;
  }

  return (
    <main className="min-h-svh bg-muted px-6 py-10 md:px-10">
      <div className="mx-auto flex max-w-5xl flex-col gap-8">
        <header className="flex items-center justify-between gap-4">
          <div><p className="text-sm text-muted-foreground">AST LMS</p><h1 className="text-2xl font-semibold">{profile ? `Welcome, ${profile.display_name}` : "Your dashboard"}</h1></div>
          <Button variant="outline" onPress={handleSignOut}>
            <HugeiconsIcon icon={Logout01Icon} aria-hidden="true" />
            Sign out
          </Button>
        </header>
        {error ? (
          <section className="rounded-xl border bg-card p-6" aria-live="polite"><h2 className="font-semibold">Account setup needed</h2><p className="mt-2 text-sm text-muted-foreground">{error}</p></section>
        ) : profile ? (
          <section className="rounded-xl border bg-card p-6"><p className="text-sm text-muted-foreground">Student panel</p><h2 className="mt-2 text-xl font-semibold">Your learning</h2><p className="mt-2 text-sm text-muted-foreground">Course enrollment, quizzes, and progress will appear here.</p></section>
        ) : null}
      </div>
    </main>
  );
}
