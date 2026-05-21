import { NextRequest, NextResponse } from "next/server";

const DEFAULT_API_BASE_URL =
  "https://zaigo-acme-brand-reviewer-docker.onrender.com";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest): Promise<NextResponse> {
  const apiBaseUrl = normalizedApiBaseUrl();
  const formData = await request.formData();

  const backendResponse = await fetch(`${apiBaseUrl}/decks`, {
    method: "POST",
    body: formData,
  });

  const body = await backendResponse.text();
  return new NextResponse(body, {
    status: backendResponse.status,
    headers: {
      "content-type":
        backendResponse.headers.get("content-type") ?? "application/json",
      "x-zaigo-proxy": "web",
    },
  });
}

function normalizedApiBaseUrl(): string {
  const configured =
    process.env.ZAIGO_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
  return configured.endsWith("/") ? configured.slice(0, -1) : configured;
}
