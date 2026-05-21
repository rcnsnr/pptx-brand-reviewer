import { FindingCard } from "./finding-card";
import type {
  Finding,
  ReviewDecisionMap,
  ReviewDecisionValue,
} from "@/lib/types";

type FindingsPanelProps = {
  findings: Finding[];
  decisions: ReviewDecisionMap;
  onDecision: (findingId: string, decision: ReviewDecisionValue) => void;
};

export function FindingsPanel({
  findings,
  decisions,
  onDecision,
}: FindingsPanelProps) {
  return (
    <aside className="rounded-3xl border border-[var(--border)] bg-[var(--card)] p-4">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--muted)]">
            Findings
          </p>
          <h2 className="text-xl font-semibold">Reviewer actions</h2>
        </div>
        <span className="rounded-full bg-[var(--card-strong)] px-3 py-1 text-sm font-semibold text-[var(--muted-strong)]">
          {findings.length}
        </span>
      </div>

      {findings.length > 0 ? (
        <div className="space-y-3">
          {findings.map((finding) => (
            <FindingCard
              key={finding.finding_id}
              finding={finding}
              decision={decisions[finding.finding_id]}
              onDecision={onDecision}
            />
          ))}
        </div>
      ) : (
        <div className="rounded-3xl border border-dashed border-[var(--border)] bg-white/70 p-6 text-center">
          <p className="font-semibold">No findings on this slide</p>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-strong)]">
            Deterministic checks did not flag this slide. This is not a
            visual/layout compliance claim.
          </p>
        </div>
      )}
    </aside>
  );
}
