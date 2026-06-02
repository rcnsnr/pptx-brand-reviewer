import type {
  ReviewDecision,
  ReviewDecisionMap,
  ReviewDecisionValue,
} from "./types";

const STORAGE_PREFIX = "pptx-brand-reviewer:";

export function reviewStorageKey(deckId: string): string {
  return `${STORAGE_PREFIX}${deckId}`;
}

export function loadReviewState(deckId: string): ReviewDecisionMap {
  if (typeof window === "undefined") {
    return {};
  }

  const raw = window.localStorage.getItem(reviewStorageKey(deckId));
  if (!raw) {
    return {};
  }

  try {
    const parsed: unknown = JSON.parse(raw);
    if (!isReviewDecisionMap(parsed)) {
      return {};
    }
    return parsed;
  } catch {
    return {};
  }
}

export function persistReviewState(
  deckId: string,
  decisions: ReviewDecisionMap,
): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(
    reviewStorageKey(deckId),
    JSON.stringify(decisions),
  );
}

export function withReviewDecision(
  current: ReviewDecisionMap,
  findingId: string,
  decision: ReviewDecisionValue,
): ReviewDecisionMap {
  return {
    ...current,
    [findingId]: {
      findingId,
      decision,
      reviewedAt: new Date().toISOString(),
    },
  };
}

function isReviewDecisionMap(value: unknown): value is ReviewDecisionMap {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }

  return Object.values(value).every(isReviewDecision);
}

function isReviewDecision(value: unknown): value is ReviewDecision {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }

  const candidate = value as Record<string, unknown>;
  return (
    typeof candidate.findingId === "string" &&
    (candidate.decision === "accepted" || candidate.decision === "rejected") &&
    typeof candidate.reviewedAt === "string"
  );
}
