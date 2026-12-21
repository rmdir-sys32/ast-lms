"use client"

import { cn } from "cn"
import Link from "next/link"
import { GoogleSignInButton } from "@/components/google-sign-in-button"
import { useAuthForm } from "@/controllers/use-auth-form"
import { HugeiconsIcon } from "@hugeicons/react"
import { Login01Icon, User02Icon } from "@hugeicons/core-free-icons"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldSeparator,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"

export function LoginForm({
  className,
  ...props
}: React.ComponentProps<"div">) {
  const { message, handleSubmit, handleAutoLogin, isSubmitting } = useAuthForm()
  return (
    <div className={cn("flex flex-col gap-6", className)} {...props}>
      <Card>
        <CardHeader className="text-center">
          <CardTitle className="text-xl">Welcome back</CardTitle>
          <CardDescription>
            Sign in to AST LMS
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit}>
            <FieldGroup>
              <Field><GoogleSignInButton /></Field>
              <FieldSeparator className="*:data-[slot=field-separator-content]:bg-card">
                Or continue with
              </FieldSeparator>
              <Field>
                <FieldLabel htmlFor="email">Email</FieldLabel>
                <Input
                  id="email"
                  name="email"
                  autoComplete="username"
                  type="email"
                  placeholder="you@example.com"
                  required
                />
              </Field>
              <Field>
                <div className="flex items-center">
                  <FieldLabel htmlFor="password">Password</FieldLabel>
                  <a
                    href="#"
                    className="ml-auto text-sm underline-offset-4 hover:underline"
                  >
                    Forgot your password?
                  </a>
                </div>
                <Input id="password" name="password" type="password" autoComplete="current-password" required />
              </Field>
              <Field>
                <div className="grid grid-cols-2 gap-3">
                  <Button type="submit" isDisabled={isSubmitting}>
                    <HugeiconsIcon icon={Login01Icon} aria-hidden="true" />
                    {isSubmitting ? "Signing in…" : "Login"}
                  </Button>
                  <Button type="button" variant="outline" isDisabled={isSubmitting} onPress={() => handleAutoLogin("instructor")}>
                    <HugeiconsIcon icon={User02Icon} aria-hidden="true" />
                    Auto Login Instructor
                  </Button>
                </div>
                <Button type="button" variant="outline" isDisabled={isSubmitting} onPress={() => handleAutoLogin("student")}>
                  <HugeiconsIcon icon={User02Icon} aria-hidden="true" />
                  Auto Login Student
                </Button>
                <FieldDescription className="text-center">
                  Don&apos;t have an account? <Link href="/signup">Sign up</Link>
                </FieldDescription>
              </Field>
            </FieldGroup>
          </form>
          {message && <p role="status" className="mt-4 text-sm text-muted-foreground">{message}</p>}
        </CardContent>
      </Card>
      <FieldDescription className="px-6 text-center">
        By clicking continue, you agree to our <a href="#">Terms of Service</a>{" "}
        and <a href="#">Privacy Policy</a>.
      </FieldDescription>
    </div>
  )
}

