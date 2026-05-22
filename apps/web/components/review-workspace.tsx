import { useMemo, useState } from "react";
import { FindingsPanel } from "./findings-panel";
import { SlidePreview } from "./slide-preview";
import { SlideRail } from "./slide-rail";
import { persistReviewState, withReviewDecision } from "@/lib/review-state";
import type {
  DeckAnalysis,
  ReviewDecisionMap,
  ReviewDecisionValue,
} from "@/lib/types";

type ReviewWorkspaceProps = {
  deck: DeckAnalysis;
  initialDecisions: ReviewDecisionMap;
  elapsedMs: number | null;
  onReset: () => void;
  onSignOut: () => void;
};

export function ReviewWorkspace({
  deck,
  initialDecisions,
  elapsedMs,
  onReset,
  onSignOut,
}: ReviewWorkspaceProps) {
  const firstSlideNumber = deck.slides[0]?.slide_number ?? 1;
  const [selectedSlideNumber, setSelectedSlideNumber] =
    useState(firstSlideNumber);
  const [decisions, setDecisions] =
    useState<ReviewDecisionMap>(initialDecisions);

  const selectedSlide = useMemo(
    () =>
      deck.slides.find((slide) => slide.slide_number === selectedSlideNumber) ??
      deck.slides[0],
    [deck.slides, selectedSlideNumber],
  );

  const reviewedCount = Object.keys(decisions).length;

  function recordDecision(
    findingId: string,
    decision: ReviewDecisionValue,
  ): void {
    const next = withReviewDecision(decisions, findingId, decision);
    setDecisions(next);
    persistReviewState(deck.deck_id, next);
  }

  if (!selectedSlide) {
    return null;
  }

  return (
    <main className="mx-auto max-w-[96rem] space-y-5 px-4 py-6 md:px-6">
      <Header
        deck={deck}
        reviewedCount={reviewedCount}
        elapsedMs={elapsedMs}
        onReset={onReset}
        onSignOut={onSignOut}
      />
      <div className="grid gap-5 lg:grid-cols-[16rem_minmax(0,1fr)_24rem]">
        <SlideRail
          slides={deck.slides}
          selectedSlideNumber={selectedSlide.slide_number}
          onSelectSlide={setSelectedSlideNumber}
        />
        <SlidePreview slide={selectedSlide} />
        <FindingsPanel
          findings={selectedSlide.findings}
          decisions={decisions}
          onDecision={recordDecision}
        />
      </div>
    </main>
  );
}

function Header({
  deck,
  reviewedCount,
  elapsedMs,
  onReset,
  onSignOut,
}: {
  deck: DeckAnalysis;
  reviewedCount: number;
  elapsedMs: number | null;
  onReset: () => void;
  onSignOut: () => void;
}) {
  return (
    <header className="rounded-[2rem] border border-[var(--border)] bg-[var(--card)] p-5 shadow-sm">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--primary)]">
            Review workspace
          </p>
          <h1 className="mt-1 text-2xl font-semibold">
            {deck.original_filename}
          </h1>
          <p className="mt-2 text-sm text-[var(--muted-strong)]">
            {deck.slide_count} slides · {deck.findings.length} findings · status{" "}
            {deck.analysis_status}
            {elapsedMs === null
              ? ""
              : ` · processed in ${Math.round(elapsedMs / 1000)}s`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-[var(--primary-soft)] px-3 py-2 text-sm font-semibold text-[var(--primary-strong)]">
            {reviewedCount} reviewed locally
          </span>
          <button
            type="button"
            className="rounded-full border border-[var(--border)] bg-white px-4 py-2 text-sm font-semibold text-[var(--muted-strong)] transition hover:bg-[var(--card-strong)]"
            onClick={onReset}
          >
            Upload another
          </button>
          <button
            type="button"
            className="rounded-full border border-[var(--border)] bg-white px-4 py-2 text-sm font-semibold text-[var(--muted-strong)] transition hover:bg-[var(--card-strong)]"
            onClick={onSignOut}
          >
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
