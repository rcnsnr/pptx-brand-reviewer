import type { NextRequest } from "next/server";

export const SESSION_COOKIE_NAME = "brand_reviewer_session";
export const SESSION_MAX_AGE_SECONDS = 10 * 60 * 60;

const TOKEN_VERSION = "v1";
const CLOCK_SKEW_SECONDS = 60;
const encoder = new TextEncoder();

export type AuthCheck =
  | { ok: true }
  | { ok: false; reason: "missing_config" | "invalid" | "expired" };

export class AuthConfigError extends Error {
  constructor(message = "Authentication is not configured.") {
    super(message);
    this.name = "AuthConfigError";
  }
}

export function getSessionCookieValue(request: NextRequest): string | null {
  return request.cookies.get(SESSION_COOKIE_NAME)?.value ?? null;
}

export async function verifyPassword(password: string): Promise<AuthCheck> {
  const expectedPassword = requiredEnv("APP_PASSWORD");
  if (!expectedPassword) {
    return { ok: false, reason: "missing_config" };
  }

  const [providedDigest, expectedDigest] = await Promise.all([
    sha256Hex(password),
    sha256Hex(expectedPassword),
  ]);

  return constantTimeEqual(providedDigest, expectedDigest)
    ? { ok: true }
    : { ok: false, reason: "invalid" };
}

export async function createSessionToken(
  issuedAtSeconds = Math.floor(Date.now() / 1000),
): Promise<string> {
  const secret = requiredEnv("APP_AUTH_SECRET");
  if (!secret) {
    throw new AuthConfigError();
  }

  const payload = `${TOKEN_VERSION}.${issuedAtSeconds}`;
  const signature = await hmacSha256Base64Url(payload, secret);
  return `${payload}.${signature}`;
}

export async function validateSessionToken(
  token: string | null | undefined,
): Promise<AuthCheck> {
  const secret = requiredEnv("APP_AUTH_SECRET");
  if (!secret) {
    return { ok: false, reason: "missing_config" };
  }
  if (!token) {
    return { ok: false, reason: "invalid" };
  }

  const parts = token.split(".");
  if (parts.length !== 3 || parts[0] !== TOKEN_VERSION) {
    return { ok: false, reason: "invalid" };
  }

  const issuedAtSeconds = Number.parseInt(parts[1] ?? "", 10);
  if (!Number.isFinite(issuedAtSeconds)) {
    return { ok: false, reason: "invalid" };
  }

  const nowSeconds = Math.floor(Date.now() / 1000);
  if (issuedAtSeconds > nowSeconds + CLOCK_SKEW_SECONDS) {
    return { ok: false, reason: "invalid" };
  }
  if (nowSeconds - issuedAtSeconds > SESSION_MAX_AGE_SECONDS) {
    return { ok: false, reason: "expired" };
  }

  const payload = `${TOKEN_VERSION}.${issuedAtSeconds}`;
  const expectedSignature = await hmacSha256Base64Url(payload, secret);
  return constantTimeEqual(parts[2] ?? "", expectedSignature)
    ? { ok: true }
    : { ok: false, reason: "invalid" };
}

export function sessionCookieOptions(): {
  httpOnly: true;
  sameSite: "lax";
  secure: boolean;
  path: "/";
  maxAge: number;
} {
  return {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: SESSION_MAX_AGE_SECONDS,
  };
}

function requiredEnv(name: string): string | null {
  const value = process.env[name]?.trim();
  return value ? value : null;
}

async function hmacSha256Base64Url(
  payload: string,
  secret: string,
): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    encoder.encode(payload),
  );
  return base64UrlEncode(new Uint8Array(signature));
}

async function sha256Hex(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(value));
  return [...new Uint8Array(digest)]
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

function base64UrlEncode(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }
  return btoa(binary)
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replace(/=+$/u, "");
}

function constantTimeEqual(left: string, right: string): boolean {
  let diff = left.length ^ right.length;
  const length = Math.max(left.length, right.length);
  for (let index = 0; index < length; index += 1) {
    diff |= (left.charCodeAt(index) || 0) ^ (right.charCodeAt(index) || 0);
  }
  return diff === 0;
}
