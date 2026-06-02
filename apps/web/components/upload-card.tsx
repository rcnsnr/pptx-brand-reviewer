import { useId, useState } from "react";

type UploadCardProps = {
  onUpload: (file: File) => void;
  isSubmitting: boolean;
};

export function UploadCard({ onUpload, isSubmitting }: UploadCardProps) {
  const inputId = useId();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  function chooseFile(file: File | null): void {
    if (!file) {
      return;
    }
    setSelectedFile(file);
  }

  return (
    <section className="mx-auto max-w-3xl rounded-[2rem] border border-[var(--border)] bg-[var(--card)] p-6 shadow-[var(--shadow)] md:p-8">
      <div className="mb-6 space-y-3 text-center">
        <p className="text-sm font-semibold uppercase tracking-[0.24em] text-[var(--primary)]">
          ACME sample brand review
        </p>
        <h1 className="text-3xl font-semibold tracking-tight text-[var(--foreground)] md:text-5xl">
          Upload a PPTX and review slide-level findings.
        </h1>
        <p className="mx-auto max-w-2xl text-base leading-7 text-[var(--muted-strong)]">
          Deterministic checks run first. Thumbnail previews are generated as a
          best-effort reviewer aid, not as a visual/layout compliance judgment.
        </p>
      </div>

      <div
        className={`rounded-3xl border border-dashed p-8 text-center transition ${
          isDragging
            ? "border-[var(--primary)] bg-[var(--primary-soft)]"
            : "border-[var(--border)] bg-white/70"
        }`}
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          chooseFile(event.dataTransfer.files.item(0));
        }}
      >
        <label htmlFor={inputId} className="block cursor-pointer">
          <span className="block text-lg font-semibold text-[var(--foreground)]">
            Choose or drop a PPTX file
          </span>
          <span className="mt-2 block text-sm text-[var(--muted)]">
            Files are sent to the backend for transient processing only.
          </span>
        </label>
        <input
          id={inputId}
          className="sr-only"
          type="file"
          accept=".pptx,application/vnd.openxmlformats-officedocument.presentationml.presentation"
          disabled={isSubmitting}
          onChange={(event) => chooseFile(event.target.files?.item(0) ?? null)}
        />
        {selectedFile ? (
          <p className="mt-4 rounded-2xl bg-[var(--card-strong)] px-4 py-3 text-sm text-[var(--muted-strong)]">
            Selected:{" "}
            <span className="font-medium text-[var(--foreground)]">
              {selectedFile.name}
            </span>
          </p>
        ) : null}
      </div>

      <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm leading-6 text-[var(--muted)]">
          Large decks can take around 1–2 minutes in low-resource environments
          while thumbnails are generated. Findings still load even if
          thumbnails fall back.
        </p>
        <button
          type="button"
          disabled={!selectedFile || isSubmitting}
          className="rounded-full bg-[var(--primary)] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[var(--primary-strong)] disabled:cursor-not-allowed disabled:bg-slate-300"
          onClick={() => {
            if (selectedFile) {
              onUpload(selectedFile);
            }
          }}
        >
          {isSubmitting ? "Processing…" : "Analyze deck"}
        </button>
      </div>
    </section>
  );
}
