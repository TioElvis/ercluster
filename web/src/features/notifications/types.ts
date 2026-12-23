import type { Lang } from "@/i18n";
import type { UserPublic } from "@/features/users/types";

export type NotificationKind = "post" | "comment" | "reply" | "follow";

export interface AppNotification {
  id: string;
  type: NotificationKind;
  actor: UserPublic;
  post_id: string | null;
  is_read: boolean;
  created_at: string;
}

export interface NotificationPage {
  items: AppNotification[];
  next_cursor: string | null;
  unread: number;
}

export type NotificationFilter = "all" | "posts" | "comments" | "follows";

export type PostNotify = "off" | "followed" | "all";

export interface NotificationSettings {
  notify_posts: PostNotify;
  notify_comments: boolean;
  notify_follows: boolean;
}

export interface PushSubscriptionBody {
  endpoint: string;
  keys: { p256dh: string; auth: string };
  lang: Lang;
}
