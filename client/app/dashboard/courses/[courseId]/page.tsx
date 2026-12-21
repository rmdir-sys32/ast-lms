import { DashboardView } from "@/views/dashboard-view";

export const instant = false;

export default async function CoursePage({ params }: { params: Promise<{ courseId: string }> }) {
  const { courseId } = await params;
  return <DashboardView key={courseId} courseId={courseId} />;
}
