import type { Metadata } from "next";

import { NotificationsView } from "@/features/notifications/components/notifications-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Notifiche: the full, paginated notification list and its settings. */
export default function Page() {
  return <NotificationsView />;
}
