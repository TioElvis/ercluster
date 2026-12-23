"use client";

/** The feed's data: filters, search, pagination, live updates and actions. */

import * as React from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "@/features/auth/components/auth-provider";
import { useRealtime } from "@/features/realtime/components/realtime-provider";
import { ApiError } from "@/shared/lib/api";
import { useI18n } from "@/shared/providers/i18n-provider";
import { boardApi } from "./api";
import { restoreFeed, saveFeed, type PostPatch } from "./feed-cache";
import { applyLiveEvent, asBoardEvent } from "./live";
import type { LikeState, PollOption, Post, PostCategory, RsvpState } from "./types";
import type { PostFormValues } from "./components/post-form/post-form-modal";

const PAGE_SIZE = 15;
const MIN_SEARCH = 2; // shortest query the server filters on

export function useFeed() {
  const { user } = useAuth();
  const { t } = useI18n();
  const router = useRouter();
  // Set when coming back from a post page: same posts, filters and scroll.
  const [restored] = React.useState(() => restoreFeed(user?.id));
  const [posts, setPosts] = React.useState<Post[]>(restored?.posts ?? []);
  // Empty set = no category filter ("Tutti"); any selected = show any-of.
  const [categories, setCategories] = React.useState<Set<PostCategory>>(
    restored?.categories ?? new Set(),
  );
  const [pollsOnly, setPollsOnly] = React.useState(restored?.pollsOnly ?? false);
  // Search box (raw text) and the debounced, trimmed query actually sent.
  const [search, setSearch] = React.useState(restored?.search ?? "");
  const [q, setQ] = React.useState(restored?.q ?? "");
  const [loading, setLoading] = React.useState(!restored);
  const [loadingMore, setLoadingMore] = React.useState(false);
  const [cursor, setCursor] = React.useState<string | null>(restored?.cursor ?? null);
  const [hasMore, setHasMore] = React.useState(restored?.hasMore ?? false);
  const [error, setError] = React.useState<string | null>(null);

  const matchesFilter = React.useCallback(
    (p: Post) =>
      (categories.size === 0 || categories.has(p.category)) &&
      (!pollsOnly || p.post_type === "poll"),
    [categories, pollsOnly],
  );

  // Debounce: only 2+ chars filter; clearing the box restores the full feed.
  React.useEffect(() => {
    const trimmed = search.trim();
    const next = trimmed.length >= MIN_SEARCH ? trimmed : "";
    const id = setTimeout(() => setQ(next), next ? 300 : 0);
    return () => clearTimeout(id);
  }, [search]);

  // A NEW post is shown while searching only if its own text/author matches the
  // query (a comment match can't be known from the post payload; it appears on
  // the next reload). Already-listed posts stay put when edited.
  const matchesQuery = React.useCallback(
    (p: Post) => {
      if (!q) return true;
      const needle = q.toLowerCase();
      return [p.title, p.content, p.author.login, p.author.display_name].some((f) =>
        (f ?? "").toLowerCase().includes(needle),
      );
    },
    [q],
  );

  const toggleCategory = React.useCallback((c: PostCategory) => {
    setCategories((prev) => {
      const next = new Set(prev);
      if (next.has(c)) next.delete(c);
      else next.add(c);
      return next;
    });
  }, []);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await boardApi.listPosts({
        categories: categories.size ? [...categories] : undefined,
        postType: pollsOnly ? "poll" : undefined,
        q: q || undefined,
        limit: PAGE_SIZE,
      });
      setPosts(page.items);
      setCursor(page.next_cursor);
      setHasMore(page.next_cursor != null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("bacheca.error"));
    } finally {
      setLoading(false);
    }
  }, [categories, pollsOnly, q, t]);

  // A restored feed skips the load until the filters (or language) change.
  const restoredLoad = React.useRef(restored ? load : null);
  React.useEffect(() => {
    if (restoredLoad.current === load) return;
    restoredLoad.current = null;
    void load();
  }, [load]);

  React.useEffect(() => {
    if (!restored) return;
    const id = requestAnimationFrame(() => window.scrollTo(0, restored.scrollY));
    return () => cancelAnimationFrame(id);
  }, [restored]);

  function openPost(id: string) {
    if (user) {
      saveFeed({
        userId: user.id,
        posts,
        categories,
        pollsOnly,
        search,
        q,
        cursor,
        hasMore,
        scrollY: window.scrollY,
      });
    }
    router.push(`/post/${id}`);
  }

  const loadMore = React.useCallback(async () => {
    if (loading || loadingMore || !hasMore || cursor == null) return;
    setLoadingMore(true);
    try {
      const page = await boardApi.listPosts({
        categories: categories.size ? [...categories] : undefined,
        postType: pollsOnly ? "poll" : undefined,
        q: q || undefined,
        cursor,
        limit: PAGE_SIZE,
      });
      setPosts((prev) => {
        const seen = new Set(prev.map((p) => p.id));
        return [...prev, ...page.items.filter((p) => !seen.has(p.id))];
      });
      setCursor(page.next_cursor);
      setHasMore(page.next_cursor != null);
    } catch {
      setHasMore(false); // stop trying on error; a filter change retries
    } finally {
      setLoadingMore(false);
    }
  }, [loading, loadingMore, hasMore, cursor, categories, pollsOnly, q]);

  // Infinite scroll: a sentinel near the bottom triggers loading older posts.
  const sentinelRef = React.useRef<HTMLDivElement | null>(null);
  React.useEffect(() => {
    const el = sentinelRef.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) void loadMore();
      },
      { rootMargin: "500px 0px" },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [loadMore]);

  function patchPost(id: string, patch: PostPatch) {
    setPosts((prev) => prev.map((p) => (p.id === id ? { ...p, ...patch } : p)));
  }

  // Live updates from other students (and echoes of our own actions).
  useRealtime((raw) => {
    const event = asBoardEvent(raw);
    setPosts((prev) => {
      if (event.type === "post.created") {
        const incoming = event.data;
        if (prev.some((p) => p.id === incoming.id)) return prev; // de-dupe own echo
        if (!matchesFilter(incoming) || !matchesQuery(incoming)) return prev;
        return [{ ...incoming, is_mine: incoming.author.id === user?.id }, ...prev];
      }
      if (event.type === "post.deleted") return prev.filter((p) => p.id !== event.data.id);
      const next = prev.map((p) => applyLiveEvent(p, event, user?.id));
      return event.type === "post.updated" ? next.filter(matchesFilter) : next;
    });
  });

  function handleLike(post: Post, state: LikeState) {
    patchPost(post.id, { liked_by_me: state.liked, like_count: state.like_count });
  }

  function handleRsvp(post: Post, state: RsvpState) {
    patchPost(post.id, {
      joined_by_me: state.joined,
      rsvp_count: state.rsvp_count,
      rsvp_full: state.rsvp_full,
    });
  }

  function handlePoll(post: Post, options: PollOption[]) {
    patchPost(post.id, { poll_options: options });
  }

  async function submitPost(values: PostFormValues, editing: Post | null) {
    const body = {
      title: values.title || null,
      content: values.content,
      category: values.category,
      post_type: values.postType,
      max_participants: values.maxParticipants,
      poll_mode: values.pollMode,
      poll_multi: values.pollMulti,
      options: values.options,
      participate: values.participate,
    };
    if (editing) {
      const updated = await boardApi.updatePost(editing.id, {
        title: body.title,
        content: body.content,
        category: body.category,
        // Capacity is editable only on a poll; post type stays fixed.
        ...(editing.post_type === "poll"
          ? { max_participants: body.max_participants }
          : {}),
      });
      setPosts((prev) =>
        prev.map((p) => (p.id === updated.id ? { ...p, ...updated } : p)).filter(matchesFilter),
      );
    } else {
      const created = await boardApi.createPost(body);
      if (matchesFilter(created) && matchesQuery(created)) {
        // The live echo may have added it first, without the viewer's flags.
        setPosts((prev) =>
          prev.some((p) => p.id === created.id)
            ? prev.map((p) => (p.id === created.id ? created : p))
            : [created, ...prev],
        );
      }
    }
  }

  async function deletePost(post: Post) {
    const snapshot = posts;
    setPosts((prev) => prev.filter((p) => p.id !== post.id));
    try {
      await boardApi.deletePost(post.id);
    } catch {
      setPosts(snapshot); // revert on failure
    }
  }

  return {
    posts,
    categories,
    setCategories,
    toggleCategory,
    pollsOnly,
    setPollsOnly,
    search,
    setSearch,
    q,
    loading,
    loadingMore,
    hasMore,
    error,
    load,
    sentinelRef,
    openPost,
    handleLike,
    handleRsvp,
    handlePoll,
    submitPost,
    deletePost,
  };
}
