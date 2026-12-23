import { request } from "@/shared/lib/api";
import type {
  NotificationFilter,
  NotificationPage,
  NotificationSettings,
  PushSubscriptionBody,
} from "./types";

export const notificationsApi = {
  list: (opts: { cursor?: string | null; filter?: NotificationFilter; limit?: number } = {}) => {
    const p = new URLSearchParams();
    if (opts.limit != null) p.set("limit", String(opts.limit));
    if (opts.cursor != null) p.set("cursor", opts.cursor);
    if (opts.filter && opts.filter !== "all") p.set("filter", opts.filter);
    const qs = p.toString();
    return request<NotificationPage>(`/notifications${qs ? `?${qs}` : ""}`);
  },
  unread: () => request<{ unread: number }>("/notifications/unread-count"),
  markRead: () => request<void>("/notifications/read-all", { method: "POST" }),
  getSettings: () => request<NotificationSettings>("/notifications/settings"),
  updateSettings: (body: Partial<NotificationSettings>) =>
    request<NotificationSettings>("/notifications/settings", {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  pushKey: () => request<{ public_key: string | null }>("/notifications/push/key"),
  pushSubscribe: (body: PushSubscriptionBody) =>
    request<void>("/notifications/push/subscribe", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  pushUnsubscribe: (endpoint: string) =>
    request<void>("/notifications/push/unsubscribe", {
      method: "POST",
      body: JSON.stringify({ endpoint }),
    }),
};
