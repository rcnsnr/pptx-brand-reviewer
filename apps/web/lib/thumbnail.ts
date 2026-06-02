import type { SlideThumbnail, ThumbnailStatus } from "./types";

const fallbackMessages: Record<string, string> = {
  thumbnail_payload_budget_exceeded:
    "Preview skipped to keep the response within its thumbnail payload budget.",
  render_slide_limit_exceeded:
    "Preview skipped because this environment renders only a bounded number of slides.",
  pdf_render_timeout: "Preview generation timed out in this environment.",
  png_render_timeout: "Preview generation timed out in this environment.",
  pdf_output_missing:
    "Preview generation did not produce an image for this slide.",
  png_output_missing:
    "Preview generation did not produce an image for this slide.",
  renderer_binary_not_found:
    "Preview renderer is unavailable in this environment.",
  pdf_renderer_binary_not_found:
    "Preview renderer is unavailable in this environment.",
  render_capability_unavailable:
    "Preview renderer is unavailable in this environment.",
  renderer_probe_timeout:
    "Preview renderer capability check timed out in this environment.",
  renderer_probe_failed:
    "Preview renderer capability check failed in this environment.",
  pdf_renderer_probe_failed:
    "Preview renderer capability check failed in this environment.",
  pdf_render_failed: "Preview generation failed while converting the deck.",
  png_render_failed: "Preview generation failed while creating slide images.",
  pdf_output_too_large:
    "Preview skipped because the intermediate PDF exceeded the configured safety limit.",
  thumbnail_payload_too_large:
    "Preview skipped because this slide image exceeded the configured thumbnail size limit.",
  png_output_invalid:
    "Preview generation produced an image that could not be safely displayed.",
  thumbnail_renderer_exception:
    "Preview generation hit an unexpected renderer error.",
  thumbnail_renderer_unavailable:
    "Preview renderer is unavailable in this environment.",
  thumbnail_result_missing: "Preview result was not returned for this slide.",
};

export function thumbnailDescription(thumbnail: SlideThumbnail | null): string {
  if (!thumbnail) {
    return "Preview was not returned by the API.";
  }

  if (thumbnail.status === "rendered") {
    return "Preview rendered for review context. Findings remain text-based.";
  }

  return thumbnail.error_code
    ? (fallbackMessages[thumbnail.error_code] ??
        "Preview is unavailable for this slide.")
    : "Preview is unavailable for this slide.";
}

export function thumbnailDiagnosticCode(
  thumbnail: SlideThumbnail | null,
): string | null {
  return thumbnail?.error_code ?? null;
}

export function thumbnailStatusLabel(
  status: ThumbnailStatus | undefined,
): string {
  switch (status) {
    case "rendered":
      return "Preview rendered";
    case "failed":
      return "Preview failed";
    case "unavailable":
      return "Preview unavailable";
    default:
      return "Preview not returned";
  }
}
