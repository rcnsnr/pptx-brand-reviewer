import type { SlideThumbnail } from "./types";

export function thumbnailDescription(thumbnail: SlideThumbnail | null): string {
  if (!thumbnail) {
    return "Preview not returned by the API.";
  }

  if (thumbnail.status === "rendered") {
    return "Preview rendered for reviewer context.";
  }

  if (thumbnail.status === "failed") {
    return thumbnail.error_code
      ? `Preview unavailable: ${thumbnail.error_code}`
      : "Preview rendering failed.";
  }

  return thumbnail.error_code
    ? `Preview unavailable: ${thumbnail.error_code}`
    : "Preview unavailable in this environment.";
}
