"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ProcessingState } from "@/components/processing-state";
import { ReviewWorkspace } from "@/components/review-workspace";
import { UploadCard } from "@/components/upload-card";
import { uploadDeck } from "@/lib/api";
import { loadReviewState } from "@/lib/review-state";
import type { DeckAnalysis, ReviewDecisionMap } from "@/lib/types";

type UiState = "idle" | "processing" | "review";

export default function HomePage() {
  const router = useRouter();
  const [state, setState] = useState<UiState>("idle");
  const [deck, setDeck] = useState<DeckAnalysis | null>(null);
  const [initialDecisions, setInitialDecisions] = useState<ReviewDecisionMap>(
    {},
  );
  const [elapsedMs, setElapsedMs] = useState<number | null>(null);
  const [startedAt, setStartedAt] = useState<number>(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSignOut(): Promise<void> {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  }

  async function handleUpload(file: File): Promise<void> {
    setErrorMessage(null);
    setStartedAt(performance.now());
    setState("processing");

    try {
      const result = await uploadDeck(file);
      const analyzedDeck = result.envelope.data;
      if (!analyzedDeck) {
        throw new Error("The API did not return analysis data.");
      }
      setDeck(analyzedDeck);
      setInitialDecisions(loadReviewState(analyzedDeck.deck_id));
      setElapsedMs(result.elapsedMs);
      setState("review");
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error ? error.message : "Deck upload failed.",
      );
      setState("idle");
    }
  }

  return (
    <div className="min-h-screen py-8">
      {state === "processing" ? (
        <ProcessingState startedAt={startedAt} />
      ) : null}
      {state === "review" && deck ? (
        <ReviewWorkspace
          deck={deck}
          initialDecisions={initialDecisions}
          elapsedMs={elapsedMs}
          onSignOut={handleSignOut}
          onReset={() => {
            setDeck(null);
            setInitialDecisions({});
            setElapsedMs(null);
            setState("idle");
          }}
        />
      ) : null}
      {state === "idle" ? (
        <div className="px-4 py-10">
          <UploadCard onUpload={handleUpload} isSubmitting={false} />
          {errorMessage ? (
            <p
              className="mx-auto mt-4 max-w-3xl rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
              role="alert"
            >
              {errorMessage}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
