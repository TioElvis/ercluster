"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { Window, WindowBar } from "@/shared/ui/card";
import { Avatar } from "@/features/users/components/avatar";
import { CategoryBadge } from "@/features/board/components/category-badge";
import { LikeButton } from "./like-button";
import { CommentList } from "./comment-list";
import { PollBox } from "./poll-box";
import { ShareButton } from "./share-button";
import { AttendeesDialog } from "./attendees-dialog";
import type { PeopleTarget } from "@/features/board/people";
import { patchSavedPost, removeSavedPost } from "@/features/board/feed-cache";
import { Skeleton } from "@/shared/ui/skeleton";
import { Linkify } from "@/shared/ui/linkify";
import { NotFoundContent } from "@/shared/layout/not-found-content";
import { relativeTime } from "@/shared/lib/time";
import { boardApi } from "@/features/board/api";
import { applyLiveEvent, asBoardEvent, upsertComment } from "@/features/board/live";
import { ApiError } from "@/shared/lib/api";
import {
  useRealtime,
  useReconnect,
} from "@/features/realtime/components/realtime-provider";
import { useAuth } from "@/features/auth/components/auth-provider";
import { useI18n } from "@/shared/providers/i18n-provider";
import { useGoBack } from "@/shared/lib/use-go-back";
import type { Comment, LikeState, PollOption, PostDetail, RsvpState } from "@/features/board/types";

/** A single post with its thread, on its own page (/post/<id>). */
export function PostView({ postId }: { postId: string }) {
  const router = useRouter();
  const goBack = useGoBack();
  const [people, setPeople] = React.useState<PeopleTarget | null>(null);
  const { user } = useAuth();
  const { t, lang } = useI18n();
  const [detail, setDetail] = React.useState<PostDetail | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [missing, setMissing] = React.useState(false);

  // The post page always opens at the top, whatever the previous page's scroll.
  React.useLayoutEffect(() => {
    window.scrollTo(0, 0);
  }, [postId]);

  React.useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setMissing(false);
    boardApi
      .getPost(postId)
      .then((d) => {
        if (!cancelled) setDetail(d);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 404) setMissing(true);
        else setError(err instanceof Error ? err.message : t("postDetail.loadError"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [postId, t]);

  React.useEffect(() => {
    if (!detail) return;
    patchSavedPost(detail.id, detail);
  }, [detail]);

  function leave() {
    removeSavedPost(postId);
    router.replace("/");
  }

  // Live updates for the post on this page.
  useRealtime((raw) => {
    const event = asBoardEvent(raw);
    if (event.type === "post.deleted") {
      if (event.data.id === postId) leave();
      return;
    }
    setDetail((d) => {
      if (!d) return d;
      const next = applyLiveEvent(d, event, user?.id);
      if (next === d) return d;
      if (event.type === "comment.created") {
        const { comment } = event.data;
        // The echo of an own comment may beat the HTTP answer.
        if (d.comments.some((c) => c.id === comment.id)) return next;
        return { ...next, comments: [...d.comments, { ...comment, is_mine: comment.author.id === user?.id }] };
      }
      if (event.type === "comment.deleted") {
        return { ...next, comments: d.comments.filter((c) => c.id !== event.data.comment_id) };
      }
      return next;
    });
  });

  // After a lost connection: reload quietly; the post may be gone by now.
  useReconnect(() => {
    boardApi
      .getPost(postId)
      .then((d) => {
        setDetail(d);
        setError(null);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 404) leave();
      });
  });

  function patch(change: (d: PostDetail) => Partial<PostDetail>) {
    setDetail((d) => (d ? { ...d, ...change(d) } : d));
  }

  function handleLike(state: LikeState) {
    patch(() => ({ liked_by_me: state.liked, like_count: state.like_count }));
  }

  function handleRsvp(state: RsvpState) {
    patch(() => ({
      joined_by_me: state.joined,
      rsvp_count: state.rsvp_count,
      rsvp_full: state.rsvp_full,
    }));
  }

  function handlePoll(options: PollOption[]) {
    patch(() => ({ poll_options: options }));
  }

  function handleAddComment(comment: Comment) {
    patch((d) => upsertComment(d, comment));
  }

  function handleDeleteComment(commentId: string) {
    patch((d) => {
      const comments = d.comments.filter((c) => c.id !== commentId);
      // The live echo may already have removed it and set the count.
      if (comments.length === d.comments.length) return {};
      return { comments, comment_count: Math.max(0, d.comment_count - 1) };
    });
  }

  if (missing) return <NotFoundContent variant="post" />;

  return (
    <section className="flex w-full flex-col gap-4">
      <button
        type="button"
        onClick={goBack}
        className="inline-flex w-fit items-center gap-1 font-mono text-xs text-[var(--text-muted)] hover:text-[var(--text)] compact:hidden"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> {t("profile.back")}
      </button>

      <Window className="retro-shadow">
        <WindowBar title={t("postDetail.bar")} />
        <div className="p-4 sm:p-5">
          {loading && (
            <div className="flex flex-col gap-3">
              <Skeleton className="h-6 w-1/3" />
              <Skeleton className="h-20 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          )}
          {error && (
            <p className="font-mono text-sm text-[var(--primary)]" role="alert">
              {error}
            </p>
          )}
          {detail && !loading && (
            <div className="flex flex-col gap-4">
              <header className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <Avatar user={detail.author} />
                  <div>
                    <Link
                      href={`/u/${detail.author.login}`}
                      className="font-mono text-sm font-bold hover:underline"
                    >
                      @{detail.author.login}
                    </Link>
                    <div className="font-mono text-[11px] text-[var(--text-muted)]">
                      {relativeTime(detail.created_at, lang)}
                    </div>
                  </div>
                </div>
                <CategoryBadge category={detail.category} />
              </header>

              {detail.title && <h1 className="font-display text-xl font-bold">{detail.title}</h1>}
              {detail.content && (
                <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                  <Linkify>{detail.content}</Linkify>
                </p>
              )}

              <div className="flex flex-wrap items-center gap-2">
                <LikeButton
                  postId={detail.id}
                  liked={detail.liked_by_me}
                  count={detail.like_count}
                  onChange={handleLike}
                />
                <ShareButton postId={detail.id} size="md" />
              </div>

              {detail.post_type === "poll" && (
                <PollBox
                  post={detail}
                  onRsvpChange={(_id, state) => handleRsvp(state)}
                  onPollChange={(_id, options) => handlePoll(options)}
                  onOpenPeople={setPeople}
                />
              )}
            </div>
          )}
        </div>
      </Window>

      {detail && !loading && (
        <Window className="retro-shadow">
          <WindowBar title={t("comments.title", { n: detail.comments.length })} />
          <div className="p-4 sm:p-5">
            <CommentList
              postId={detail.id}
              comments={detail.comments}
              onAdd={handleAddComment}
              onDelete={handleDeleteComment}
            />
          </div>
        </Window>
      )}

      <AttendeesDialog
        target={people}
        onOpenChange={(open) => !open && setPeople(null)}
      />
    </section>
  );
}
