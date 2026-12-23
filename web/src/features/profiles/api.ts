import { request } from "@/shared/lib/api";
import type { Profile } from "./types";

const followPath = (login: string) => `/users/${encodeURIComponent(login)}/follow`;

export const profilesApi = {
  // no-store: the browser would keep the old follow state for a minute.
  get: (login: string) =>
    request<Profile>(`/profile/${encodeURIComponent(login)}`, { cache: "no-store" }),
  follow: (login: string) => request<void>(followPath(login), { method: "POST" }),
  unfollow: (login: string) => request<void>(followPath(login), { method: "DELETE" }),
};
