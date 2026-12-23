import type { UserMe } from "@/features/auth/types";
import { request } from "@/shared/lib/api";
import type { AvatarStyle } from "./types";

export const usersApi = {
  regenerateAvatar: (style: AvatarStyle) =>
    request<UserMe>("/me/avatar", { method: "POST", body: JSON.stringify({ style }) }),
  resetAvatar: () => request<UserMe>("/me/avatar", { method: "DELETE" }),
};
