"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

export default function LoginPage() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ): Promise<void> {
    event.preventDefault();
    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ password }),
      });

      if (!response.ok) {
        setErrorMessage("The password was not accepted.");
        return;
      }

      router.replace("/");
      router.refresh();
    } catch {
      setErrorMessage("Sign in failed. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-10">
      <section className="w-full max-w-md rounded-[2rem] border border-[var(--border)] bg-[var(--card)] p-6 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--primary)]">
          Zaigo ACME reviewer
        </p>
        <h1 className="mt-2 text-3xl font-semibold">Password required</h1>
        <p className="mt-3 text-sm leading-6 text-[var(--muted-strong)]">
          This private case-study demo is protected. Enter the review password
          to upload a deck and inspect deterministic findings.
        </p>
        <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
          <div>
            <label className="text-sm font-semibold" htmlFor="password">
              Demo password
            </label>
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              className="mt-2 w-full rounded-2xl border border-[var(--border)] bg-white px-4 py-3 text-base outline-none transition focus:border-[var(--primary)] focus:ring-4 focus:ring-[var(--primary-soft)]"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-describedby={errorMessage ? "login-error" : undefined}
            />
          </div>
          {errorMessage ? (
            <p
              id="login-error"
              className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
              role="alert"
              aria-live="polite"
            >
              {errorMessage}
            </p>
          ) : null}
          <button
            type="submit"
            className="w-full rounded-full bg-[var(--primary)] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[var(--primary-strong)] disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isSubmitting || password.length === 0}
          >
            {isSubmitting ? "Checking…" : "Enter reviewer workspace"}
          </button>
        </form>
      </section>
    </main>
  );
}
