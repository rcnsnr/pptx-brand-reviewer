import {
  thumbnailDescription,
  thumbnailDiagnosticCode,
  thumbnailStatusLabel,
} from "@/lib/thumbnail";
import type { SlideAnalysis } from "@/lib/types";

export function SlidePreview({ slide }: { slide: SlideAnalysis }) {
  const thumbnail = slide.thumbnail;
  const diagnosticCode = thumbnailDiagnosticCode(thumbnail);
  const imageDataUrl =
    thumbnail?.status === "rendered" &&
    thumbnail.content_type === "image/png" &&
    typeof thumbnail.data_url === "string"
      ? thumbnail.data_url
      : null;

  return (
    <section className="rounded-3xl border border-[var(--border)] bg-[var(--card)] p-4 shadow-sm">
      <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--muted)]">
            Preview
          </p>
          <h2 className="text-xl font-semibold">Slide {slide.slide_number}</h2>
          {slide.title ? (
            <p className="mt-1 text-sm text-[var(--muted-strong)]">
              {slide.title}
            </p>
          ) : null}
        </div>
        <span className="rounded-full border border-[var(--border)] bg-white px-3 py-1 text-xs font-medium text-[var(--muted-strong)]">
          {thumbnailStatusLabel(thumbnail?.status)}
        </span>
      </div>

      <div className="flex min-h-[22rem] items-center justify-center rounded-3xl border border-[var(--border)] bg-[var(--card-strong)] p-3">
        {imageDataUrl ? (
          // eslint-disable-next-line @next/next/no-img-element -- API returns data URLs, not remote image assets.
          <img
            src={imageDataUrl}
            alt={`Slide ${slide.slide_number} preview`}
            className="max-h-[34rem] rounded-2xl border border-white bg-white object-contain shadow-lg"
          />
        ) : (
          <div className="max-w-md text-center">
            <div
              aria-hidden="true"
              className="mx-auto mb-4 h-16 w-16 rounded-2xl bg-white/80 shadow-inner"
            />
            <p className="text-base font-semibold">
              Slide preview is not available
            </p>
            <p className="mt-2 text-sm leading-6 text-[var(--muted-strong)]">
              {thumbnailDescription(thumbnail)} Text findings are still
              available for review.
            </p>
            {diagnosticCode ? (
              <p className="mt-3 text-xs text-[var(--muted)]">
                Diagnostic code:{" "}
                <code className="rounded bg-white px-1.5 py-0.5">
                  {diagnosticCode}
                </code>
              </p>
            ) : null}
          </div>
        )}
      </div>
    </section>
  );
}
