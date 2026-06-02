import { useEffect, useState } from "react";

const steps = [
  "Uploading deck",
  "Parsing slides",
  "Running deterministic checks",
  "Rendering preview thumbnails, best-effort",
] as const;

export function ProcessingState({ startedAt }: { startedAt: number }) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setElapsedSeconds(
        Math.max(0, Math.floor((performance.now() - startedAt) / 1000)),
      );
    }, 1000);
    return () => window.clearInterval(timer);
  }, [startedAt]);

  const activeStep = Math.min(
    Math.floor(elapsedSeconds / 24),
    steps.length - 1,
  );

  return (
    <section className="mx-auto max-w-3xl rounded-[2rem] border border-[var(--border)] bg-[var(--card)] p-8 shadow-[var(--shadow)]">
      <div className="flex items-center gap-4">
        <div className="h-12 w-12 animate-spin rounded-full border-4 border-[var(--primary-soft)] border-t-[var(--primary)]" />
        <div>
          <h1 className="text-2xl font-semibold">Analyzing deck…</h1>
          <p className="text-sm text-[var(--muted)]" aria-live="polite">
            Elapsed: {elapsedSeconds}s
          </p>
        </div>
      </div>

      <p className="mt-6 rounded-2xl bg-[var(--primary-soft)] px-4 py-3 text-sm leading-6 text-[var(--primary-strong)]">
        Large decks can take around 1–2 minutes in low-resource environments
        while thumbnails are generated. Findings still load even if thumbnails
        fall back.
      </p>

      <ol className="mt-6 space-y-3" aria-label="Processing steps">
        {steps.map((step, index) => (
          <li key={step} className="flex items-center gap-3 text-sm">
            <span
              className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold ${
                index <= activeStep
                  ? "bg-[var(--primary)] text-white"
                  : "bg-[var(--card-strong)] text-[var(--muted)]"
              }`}
            >
              {index + 1}
            </span>
            <span
              className={
                index === activeStep
                  ? "font-semibold text-[var(--foreground)]"
                  : "text-[var(--muted)]"
              }
            >
              {step}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
