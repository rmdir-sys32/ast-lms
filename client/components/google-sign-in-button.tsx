import { Button } from "@/components/ui/button";

export function GoogleSignInButton() {
  return (
    <Button variant="outline" type="button" isDisabled aria-label="Continue with Google (setup pending)">
      Continue with Google
    </Button>
  );
}
