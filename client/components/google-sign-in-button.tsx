import { Button } from "@/components/ui/button";
import { HugeiconsIcon } from "@hugeicons/react";
import { GoogleIcon } from "@hugeicons/core-free-icons";

export function GoogleSignInButton() {
  return (
    <Button variant="outline" type="button" isDisabled aria-label="Continue with Google (setup pending)">
<HugeiconsIcon icon={GoogleIcon} aria-hidden="true" />
Continue with Google
    </Button>
  );
}
