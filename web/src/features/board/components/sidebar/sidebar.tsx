"use client";

import { Pin } from "lucide-react";

import { cn } from "@/shared/lib/utils";
import { useI18n } from "@/shared/providers/i18n-provider";
import { CommunityEvents } from "./community-events";
import { UpcomingEvents } from "./upcoming-events";

export function Sidebar({
  className,
  onOpenPost,
  onShowPolls,
}: {
  className?: string;
  /** Opens a post's page (the Feed saves its state first). */
  onOpenPost?: (postId: string) => void;
  /** Activates the polls filter on the board (owned by the Feed). */
  onShowPolls?: () => void;
}) {
  return (
    <aside className={cn("flex min-w-0 flex-col gap-4", className)}>
      <UpcomingEvents />
      <CommunityEvents onOpenPost={onOpenPost} onShowPolls={onShowPolls} />
      <PinnedNotice />
    </aside>
  );
}

function PinnedNotice() {
  const { t } = useI18n();
  return (
    <div
      className="border p-4 retro-shadow rounded-[var(--radius-card)]"
      style={{
        background: "var(--notice-bg)",
        color: "var(--notice-fg)",
        borderColor: "var(--notice-border)",
      }}
    >
      <div className="mb-1.5 flex items-center gap-1.5 font-mono text-[11px] font-bold">
        <Pin className="h-3.5 w-3.5" /> {t("sidebar.pinnedLabel")}
      </div>
      <p className="text-sm leading-relaxed">{t("sidebar.pinnedBody")}</p>
    </div>
  );
}
