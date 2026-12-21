"use client";

import { useState } from "react";

export function LoginForm() {
  const [message, setMessage] = useState("");

  return (
    <form
      className="flex flex-col gap-6"
      onSubmit={(event) => {
        event.preventDefault();
        setMessage("Sign-in is not connected yet. Authentication setup is pending.");
      }}
    >
      <div className="flex flex-col items-center gap-3 text-center">
        <span className="flex size-11 items-center justify-center rounded-xl bg-foreground text-sm font-semibold tracking-tight text-background">AST</span>
        <div className="space-y-2">
          <h1 className="text-2xl font-semibold tracking-tight">Welcome back</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">Sign in to your learning account</p>
        </div>
      </div>
      <div className="grid gap-5">
        <div className="grid gap-2">
          <label htmlFor="email" className="text-sm font-medium">Email</label>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="username"
            placeholder="you@example.com"
            required
            className="h-10 w-full rounded-md border border-zinc-300 bg-transparent px-3 text-sm outline-none placeholder:text-zinc-500 focus-visible:border-foreground focus-visible:ring-2 focus-visible:ring-zinc-400/40 dark:border-zinc-700"
          />
        </div>
        <div className="grid gap-2">
          <label htmlFor="password" className="text-sm font-medium">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            className="h-10 w-full rounded-md border border-zinc-300 bg-transparent px-3 text-sm outline-none focus-visible:border-foreground focus-visible:ring-2 focus-visible:ring-zinc-400/40 dark:border-zinc-700"
          />
        </div>
        <button type="submit" className="h-10 w-full rounded-md bg-foreground px-4 text-sm font-medium text-background transition-opacity hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-foreground">
          Sign in
        </button>
      </div>
      {message && <p role="status" className="text-center text-sm text-zinc-600 dark:text-zinc-400">{message}</p>}
    </form>
  );
}
