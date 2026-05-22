import { NextRequest, NextResponse } from "next/server";
import {
  AuthConfigError,
  SESSION_COOKIE_NAME,
  createSessionToken,
  sessionCookieOptions,
  verifyPassword,
} from "@/lib/auth";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type LoginPayload = {
  password?: unknown;
};

export async function POST(request: NextRequest): Promise<NextResponse> {
  const payload = await readPayload(request);
  if (typeof payload.password !== "string") {
    return NextResponse.json(
      {
        error: {
          code: "invalid_login_request",
          message: "Password is required.",
        },
      },
      { status: 400 },
    );
  }

  const passwordCheck = await verifyPassword(payload.password);
  if (!passwordCheck.ok) {
    const status = passwordCheck.reason === "missing_config" ? 503 : 401;
    const code =
      passwordCheck.reason === "missing_config"
        ? "auth_not_configured"
        : "invalid_password";
    return NextResponse.json(
      { error: { code, message: "Unable to authenticate." } },
      { status },
    );
  }

  try {
    const response = NextResponse.json({ ok: true });
    response.cookies.set(
      SESSION_COOKIE_NAME,
      await createSessionToken(),
      sessionCookieOptions(),
    );
    return response;
  } catch (error) {
    if (error instanceof AuthConfigError) {
      return NextResponse.json(
        {
          error: {
            code: "auth_not_configured",
            message: "Unable to authenticate.",
          },
        },
        { status: 503 },
      );
    }
    throw error;
  }
}

async function readPayload(request: NextRequest): Promise<LoginPayload> {
  try {
    const payload: unknown = await request.json();
    return isLoginPayload(payload) ? payload : {};
  } catch {
    return {};
  }
}

function isLoginPayload(payload: unknown): payload is LoginPayload {
  return typeof payload === "object" && payload !== null;
}
