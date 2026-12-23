import { apiUrl, request } from "@/shared/lib/api";
import type { UserMe } from "./types";

/** Absolute URL that begins the OAuth login (full-page navigation). */
export function loginUrl(): string {
  return apiUrl("/auth/login");
}

export const authApi = {
  // A hung connection to a sleeping API must not block forever: abort after 25 s
  // (the caller then treats it like "API waking up").
  me: () => request<UserMe>("/me", { signal: AbortSignal.timeout(25_000) }),
  /** Cheap liveness probe: true once the API answers. */
  health: async (): Promise<boolean> => {
    try {
      const res = await fetch(apiUrl("/health"), {
        cache: "no-store",
        signal: AbortSignal.timeout(8_000),
      });
      return res.ok;
    } catch {
      return false;
    }
  },
  logout: () => request<{ detail: string }>("/auth/logout", { method: "POST" }),
};
