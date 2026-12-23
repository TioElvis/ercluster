import type { NextConfig } from "next";

/** Required variables have no default: `dev`, `build` and `start` stop here. */
const REQUIRED = [
  "NEXT_PUBLIC_SITE_URL",
  "NEXT_PUBLIC_API_URL",
  "NEXT_PUBLIC_STAFF_EMAIL",
] as const;

const missing = REQUIRED.filter((name) => !process.env[name]?.trim());
if (missing.length > 0) {
  throw new Error(
    `Missing environment variables: ${missing.join(", ")}. ` +
      "Set them in web/.env.local (see web/.env.example).",
  );
}

function originOf(name: (typeof REQUIRED)[number]): string {
  const value = process.env[name]!;
  if (!/^https?:\/\//.test(value) || !URL.canParse(value)) {
    throw new Error(`${name} must be a full address starting with http:// or https://`);
  }
  return new URL(value).origin;
}

originOf("NEXT_PUBLIC_SITE_URL");
// The API (REST, WebSocket, embedded files) is the only other origin the app uses.
const API_ORIGIN = originOf("NEXT_PUBLIC_API_URL");
const API_WS_ORIGIN = API_ORIGIN.replace(/^http/, "ws");

const isDev = process.env.NODE_ENV !== "production";

const csp = [
  "default-src 'self'",
  // Next.js injects inline bootstrap scripts; dev also needs eval for HMR.
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
  "font-src 'self' data: https://fonts.gstatic.com",
  // api.dicebear.com serves the funny avatars.
  `img-src 'self' data: blob: ${API_ORIGIN} https://api.dicebear.com`,
  `connect-src 'self' ${API_ORIGIN} ${API_WS_ORIGIN}`,
  `frame-src ${API_ORIGIN}`, // inline PDFs
  "worker-src 'self'", // push-notification service worker
  "manifest-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
];

const nextConfig: NextConfig = {
  reactStrictMode: true,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
