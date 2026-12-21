import { LoginView } from "@/views/login-view";

// Skip instant-navigation validation for this authentication entry point.
export const instant = false;

export default function LoginPage() {
  return <LoginView />;
}
