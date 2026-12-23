/** HTTP client for the backend. The session is an httpOnly cookie, so every
 * request sends credentials. Each feature declares its calls in its `api.ts`. */

import { API_URL } from "./env";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function apiUrl(path: string): string {
  return `${API_URL}${path}`;
}

/** The message of an error body; validation errors come as a list. */
function errorDetail(data: unknown): string | null {
  if (!data || typeof data !== "object" || !("detail" in data)) return null;
  const { detail } = data as { detail: unknown };
  if (!Array.isArray(detail)) return String(detail);
  const first = detail[0] as { msg?: string } | undefined;
  return first?.msg?.replace(/^Value error, /, "") ?? null;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), {
    ...init,
    credentials: "include",
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });

  if (res.status === 204) {
    return undefined as T;
  }

  let data: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!res.ok) {
    throw new ApiError(res.status, errorDetail(data) ?? `Errore ${res.status}`);
  }

  return data as T;
}
