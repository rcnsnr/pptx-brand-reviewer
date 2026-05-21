import type { Severity } from "@/lib/types";

const severityStyles: Record<Severity, string> = {
  high: "border-red-200 bg-red-50 text-red-800",
  medium: "border-amber-200 bg-amber-50 text-amber-800",
  low: "border-slate-200 bg-slate-50 text-slate-700",
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span
      className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${severityStyles[severity]}`}
    >
      {severity}
    </span>
  );
}

export function ConfidenceBadge({ confidence }: { confidence: number }) {
  return (
    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800">
      {Math.round(confidence * 100)}% confidence
    </span>
  );
}
