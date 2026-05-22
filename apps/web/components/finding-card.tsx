import { ConfidenceBadge, SeverityBadge } from "./status-badge";
import type { Finding, ReviewDecision, ReviewDecisionValue } from "@/lib/types";

type FindingCardProps = {
  finding: Finding;
  decision: ReviewDecision | undefined;
  onDecision: (findingId: string, decision: ReviewDecisionValue) => void;
};

export function FindingCard({
  finding,
  decision,
  onDecision,
}: FindingCardProps) {
  const decisionLabel =
    decision?.decision === "accepted"
      ? "Accepted locally"
      : decision?.decision === "rejected"
        ? "Rejected locally"
        : null;

  return (
    <article className="rounded-3xl border border-[var(--border)] bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center gap-2">
        <SeverityBadge severity={finding.severity} />
        <ConfidenceBadge confidence={finding.confidence} />
        {decisionLabel ? (
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-700">
            {decisionLabel}
          </span>
        ) : null}
      </div>

      <h3 className="mt-3 text-lg font-semibold text-[var(--foreground)]">
        {finding.title}
      </h3>
      <p className="mt-2 text-sm leading-6 text-[var(--muted-strong)]">
        {finding.summary}
      </p>

      {finding.evidence.length > 0 ? (
        <div className="mt-4 rounded-2xl bg-[var(--card-strong)] p-3">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--muted)]">
            Evidence
          </p>
          <ul className="mt-2 space-y-1 text-sm text-[var(--foreground)]">
            {finding.evidence.map((item) => (
              <li key={item}>“{item}”</li>
            ))}
          </ul>
        </div>
      ) : null}

      <details className="mt-4 rounded-2xl border border-[var(--border)] px-3 py-2 text-sm text-[var(--muted-strong)]">
        <summary className="cursor-pointer font-medium">
          Technical details
        </summary>
        <dl className="mt-2 grid gap-1 text-xs">
          <div className="flex justify-between gap-4">
            <dt>Internal rule key</dt>
            <dd className="font-mono text-[var(--foreground)]">
              {finding.rule_key}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt>Slide</dt>
            <dd>{finding.slide_number ?? "Deck-level"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt>Rule family</dt>
            <dd>{finding.brand_rule.category}</dd>
          </div>
        </dl>
      </details>

      <div className="mt-4 flex gap-2">
        <button
          type="button"
          className="flex-1 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm font-semibold text-emerald-800 transition hover:bg-emerald-100"
          onClick={() => onDecision(finding.finding_id, "accepted")}
        >
          Accept
        </button>
        <button
          type="button"
          className="flex-1 rounded-full border border-slate-200 bg-slate-50 px-3 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
          onClick={() => onDecision(finding.finding_id, "rejected")}
        >
          Reject
        </button>
      </div>
    </article>
  );
}
