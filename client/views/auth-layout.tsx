import type { ReactNode } from "react";
import Link from "next/link";
import { HugeiconsIcon } from "@hugeicons/react";
import { LayoutBottomIcon } from "@hugeicons/core-free-icons";

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="auth-scene flex min-h-svh flex-col lg:flex-row">
      <section className="auth-story relative flex min-h-[280px] flex-1 flex-col justify-between overflow-hidden px-7 py-8 text-white sm:px-12 sm:py-12 lg:min-h-svh lg:px-16 lg:py-14">
        <div className="auth-orbit" aria-hidden="true"><span /><span /><span /></div>
        <Link href="/" className="relative z-10 flex w-fit items-center gap-3 font-medium">
          <div className="flex size-10 items-center justify-center rounded-[15px] bg-white text-[#1A5BFA]">
            <HugeiconsIcon icon={LayoutBottomIcon} strokeWidth={2} className="size-5" />
          </div>
          <span className="text-lg tracking-[-0.02em]">AST LMS</span>
        </Link>
        <div className="relative z-10 max-w-xl py-10 lg:py-0">
          <p className="auth-label mb-5 text-blue-100">LEARN · PRACTICE · PROGRESS</p>
          <h1 className="max-w-[12ch] text-5xl font-medium leading-[1.04] tracking-[-0.035em] sm:text-6xl">Make room for what’s next.</h1>
          <p className="mt-6 max-w-md text-base leading-7 text-blue-100">A focused place to learn, build understanding, and see how far you’ve come.</p>
        </div>
        <p className="relative z-10 text-sm text-blue-100">Built for curious minds.</p>
      </section>

      <section className="auth-form-side flex flex-1 items-center justify-center px-6 py-12 sm:px-10 lg:min-h-svh lg:px-14">
        <div className="w-full max-w-[420px]">{children}</div>
      </section>
    </main>
  );
}
