import type { SlideAnalysis } from "@/lib/types";

type SlideRailProps = {
  slides: SlideAnalysis[];
  selectedSlideNumber: number;
  onSelectSlide: (slideNumber: number) => void;
};

export function SlideRail({
  slides,
  selectedSlideNumber,
  onSelectSlide,
}: SlideRailProps) {
  return (
    <nav
      aria-label="Slides"
      className="rounded-3xl border border-[var(--border)] bg-[var(--card)] p-3"
    >
      <h2 className="px-2 py-2 text-xs font-semibold uppercase tracking-[0.18em] text-[var(--muted)]">
        Slides
      </h2>
      <div className="flex gap-2 overflow-x-auto lg:block lg:space-y-2 lg:overflow-visible">
        {slides.map((slide) => {
          const isSelected = slide.slide_number === selectedSlideNumber;
          const findingCount = slide.findings.length;
          return (
            <button
              key={slide.slide_number}
              type="button"
              aria-current={isSelected ? "true" : undefined}
              className={`min-w-32 rounded-2xl border px-3 py-3 text-left transition lg:w-full ${
                isSelected
                  ? "border-[var(--primary)] bg-[var(--primary-soft)] text-[var(--primary-strong)]"
                  : "border-transparent bg-white/60 text-[var(--muted-strong)] hover:border-[var(--border)]"
              }`}
              onClick={() => onSelectSlide(slide.slide_number)}
            >
              <span className="block text-sm font-semibold">
                Slide {slide.slide_number}
              </span>
              <span className="mt-1 block text-xs">
                {findingCount === 0
                  ? "No deterministic findings"
                  : findingCount === 1
                    ? "1 finding"
                    : `${findingCount} findings`}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
