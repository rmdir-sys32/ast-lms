import { SignupView } from "@/views/signup-view";

// Skip instant-navigation validation for this authentication entry point.
export const instant = false;

export default function SignupPage() {
  return <SignupView />;
}
