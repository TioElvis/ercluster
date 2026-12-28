"use client";

import * as React from "react";

import { boardApi } from "@/features/board/api";
import { applyLiveEvent, asBoardEvent } from "@/features/board/live";
import type { Post } from "@/features/board/types";
import {
  useRealtime,
  useReconnect,
} from "@/features/realtime/components/realtime-provider";
import { Window, WindowBar } from "@/shared/ui/card";
import { Skeleton } from "@/shared/ui/skeleton";
import { useI18n } from "@/shared/providers/i18n-provider";

/** Card teaser for the "eventi non ufficiali": the latest community polls. */
export function CommunityEvents({
  onOpenPost,
  onShowPolls,
}: {
  onOpenPost?: (postId: string) => void;
  onShowPolls?: () => void;
}) {
  const { t } = useI18n();
  const [polls, setPolls] = React.useState<Post[] | null>(null);
  const [failed, setFailed] = React.useState(false);

  const refetch = React.useCallback(() => {
    boardApi
      .listPosts({ postType: "poll", limit: 3 })
      .then((page) => {
        setPolls(page.items);
        setFailed(false);
      })
      .catch(() => setFailed(true));
  }, []);

  React.useEffect(() => {
    refetch();
  }, [refetch]);

  useReconnect(refetch);

  // Live: keep the teaser in sync with new/updated/removed/voted polls.
  useRealtime((raw) => {
    const event = asBoardEvent(raw);
    setPolls((prev) => {
      if (!prev) return prev;
      if (event.type === "post.created") {
        if (event.data.post_type !== "poll") return prev;
        return [event.data, ...prev.filter((p) => p.id !== event.data.id)].slice(0, 3);
      }
      if (event.type === "post.deleted") {
        return prev.filter((p) => p.id !== event.data.id);
      }
      return prev.map((p) => applyLiveEvent(p, event));
    });
    // Back to three after one is removed.
    if (event.type === "post.deleted" && polls?.some((p) => p.id === event.data.id)) refetch();
  });

  return (
    <Window className="retro-shadow">
      <WindowBar title={t("sidebar.communityBar")} />
      <div className="flex flex-col gap-2 p-3">
        {polls === null && !failed && (
          <>
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </>
        )}
        {failed && (
          <p className="font-mono text-xs text-[var(--text-muted)]">
            {t("sidebar.communityFailed")}
          </p>
        )}
        {polls && polls.length === 0 && (
          <p className="font-mono text-xs text-[var(--text-muted)]">
            {t("sidebar.communityEmpty")}
          </p>
        )}
        {polls?.map((p) => {
          const isOptions = p.poll_mode === "options";
          const votes = p.poll_options.reduce((sum, o) => sum + o.vote_count, 0);
          const body = (
            <div className="min-w-0 flex-1">
              <div className="truncate font-mono text-xs font-bold">{p.title ?? p.content}</div>
              <div className="truncate font-mono text-[11px] text-[var(--text-muted)]">
                {isOptions ? (
                  <>
                    {votes} {t("pollBox.votesWord")}
                  </>
                ) : (
                  <>
                    {p.rsvp_count}
                    {p.max_participants ? `/${p.max_participants}` : ""} {t("sidebar.inWord")}
                    {p.rsvp_full ? ` · ${t("common.full")}` : ""}
                  </>
                )}
              </div>
            </div>
          );
          const cls =
            "flex w-full items-center gap-3 border border-[var(--border-subtle)] p-2 text-left transition-colors hover:border-[var(--border)] hover:bg-[var(--surface-2)] rounded-[var(--radius-inner)]";
          // Clicking opens the full post dialog (handled by the Feed); without a
          // handler we fall back to activating the Sondaggi filter.
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => (onOpenPost ? onOpenPost(p.id) : onShowPolls?.())}
              aria-label={t("sidebar.openPost", { name: p.title ?? t("sidebar.pollFallback") })}
              className={cls}
            >
              {body}
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => onShowPolls?.()}
          className="mt-1 text-center font-mono text-xs text-[var(--primary)] hover:underline"
        >
          {t("sidebar.communityAll")}
        </button>
      </div>
    </Window>
  );
}
