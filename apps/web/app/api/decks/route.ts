import { NextRequest, NextResponse } from "next/server";
import { getSessionCookieValue, validateSessionToken } from "@/lib/auth";

const DEFAULT_API_BASE_URL =
  "https://zaigo-acme-brand-reviewer-docker.onrender.com";
const PROXY_SECRET_HEADER = "X-Zaigo-Proxy-Secret";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest): Promise<NextResponse> {
  const session = await validateSessionToken(getSessionCookieValue(request));
  if (!session.ok) {
    return jsonError(
      request,
      401,
      "authentication_required",
      "Authentication is required.",
    );
  }

  const proxySecret = process.env.ZAIGO_BACKEND_PROXY_SECRET?.trim();
  if (!proxySecret) {
    return jsonError(
      request,
      503,
      "proxy_secret_not_configured",
      "Deck upload is not configured.",
    );
  }

  const apiBaseUrl = normalizedApiBaseUrl();
  const formData = await request.formData();

  const backendResponse = await fetch(`${apiBaseUrl}/decks`, {
    method: "POST",
    body: formData,
    headers: {
      [PROXY_SECRET_HEADER]: proxySecret,
    },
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

function jsonError(
  request: NextRequest,
  status: number,
  code: string,
  message: string,
): NextResponse {
  return NextResponse.json(
    {
      data: null,
      error: {
        code,
        message,
        details: [],
        retryable: false,
      },
      meta: {
        request_id:
          request.headers.get("x-request-id") ?? `web_${crypto.randomUUID()}`,
        timestamp: new Date().toISOString(),
      },
    },
    { status },
  );
}
