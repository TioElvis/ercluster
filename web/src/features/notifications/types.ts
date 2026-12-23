import type { Lang } from "@/i18n";

export interface PushSubscriptionBody {
  endpoint: string;
  keys: { p256dh: string; auth: string };
  lang: Lang;
}
