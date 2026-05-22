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
          <p className="font-semibold">No deterministic findings</p>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-strong)]">
            This slide was not flagged by deterministic text checks. Manual
            visual review may still reveal layout issues; this MVP does not
            automatically score visual overlap, spacing, or position.
          </p>
        </div>
      )}
    </aside>
  );
}
