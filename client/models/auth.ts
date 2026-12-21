export type UserRole = "instructor" | "student";

export type ApplicationProfile = {
  id: string;
  role: UserRole;
  display_name: string;
};
