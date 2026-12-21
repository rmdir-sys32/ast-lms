import type { ApplicationProfile } from "@/models/auth";
import { createClient } from "@/utils/supabase/client";

let profileRequest: Promise<ApplicationProfile> | null = null;

export function getApplicationProfile(): Promise<ApplicationProfile> {
  if (!profileRequest) {
    profileRequest = loadApplicationProfile().finally(() => {
      profileRequest = null;
    });
  }

  return profileRequest;
}

async function loadApplicationProfile(): Promise<ApplicationProfile> {
  const { data, error } = await createClient().auth.getSession();
  if (error) throw error;
  if (!data.session) throw new Error("Your session has expired. Sign in again.");

  const response = await fetch("/api/me", {
    headers: { Authorization: `Bearer ${data.session.access_token}` },
    cache: "no-store",
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 403) throw new Error("Your account is signed in but has no LMS role. An administrator must assign instructor or student in user_profiles.");
    throw new Error(result.detail ?? "Could not load your LMS profile.");
  }
  const profile = result as ApplicationProfile;
  const dashboardResponse = await fetch(
    `/api/${profile.role}/dashboard`,
    {
      headers: { Authorization: `Bearer ${data.session.access_token}` },
      cache: "no-store",
    },
  );
  const dashboard = await dashboardResponse.json().catch(() => ({}));
  if (!dashboardResponse.ok) {
    throw new Error(dashboard.detail ?? `Could not load the ${profile.role} dashboard.`);
  }
  return profile;
}
