import { request } from "@/shared/lib/api";
import type { PushSubscriptionBody } from "./types";

export const notificationsApi = {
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
