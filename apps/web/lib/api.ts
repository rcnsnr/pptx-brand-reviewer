import type { DeckAnalysis, Envelope } from "./types";

export type UploadResult = {
  envelope: Envelope<DeckAnalysis>;
  elapsedMs: number;
};

export async function uploadDeck(file: File): Promise<UploadResult> {
  const formData = new FormData();
  formData.append("file", file);

  const startedAt = performance.now();
  const response = await fetch("/api/decks", {
    method: "POST",
    body: formData,
  });
  const elapsedMs = performance.now() - startedAt;
  const payload = (await response.json()) as Envelope<DeckAnalysis>;

  if (!response.ok || payload.error || !payload.data) {
    const message = payload.error?.message ?? "Deck upload failed.";
    throw new Error(message);
  }

  return { envelope: payload, elapsedMs };
}
