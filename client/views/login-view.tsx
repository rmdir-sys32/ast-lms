import { LoginForm } from "@/components/login-form";
import { AuthLayout } from "@/views/auth-layout";

export function LoginView() {
  return <AuthLayout><LoginForm /></AuthLayout>;
}
