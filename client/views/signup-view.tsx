import { SignupForm } from "@/components/signup-form";
import { AuthLayout } from "@/views/auth-layout";

export function SignupView() {
  return <AuthLayout><SignupForm /></AuthLayout>;
}
