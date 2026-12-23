/** How live events change the posts a student is looking at. */

import type { RealtimeEvent } from "@/features/realtime/types";
import type { BoardEvent, Comment, Post, PostDetail } from "./types";

export function asBoardEvent(event: RealtimeEvent): BoardEvent {
  return event as BoardEvent;
}

/**
 * An edited post, keeping what only this viewer knows: the broadcast has every
 * personal flag set to false.
 */
function mergeUpdate<T extends Post>(current: T, incoming: PostDetail, myId?: string): T {
  const voted = new Set(current.poll_options.filter((o) => o.voted_by_me).map((o) => o.id));
  return {
    ...current,
    ...incoming,
    ...("comments" in current ? { comments: current.comments } : {}),
    is_mine: incoming.author.id === myId,
    liked_by_me: current.liked_by_me,
    joined_by_me: current.joined_by_me,
    poll_options: incoming.poll_options.map((o) => ({ ...o, voted_by_me: voted.has(o.id) })),
  };
}

/** `post` after `event`; the same object when the event is about another post. */
export function applyLiveEvent<T extends Post>(post: T, event: BoardEvent, myId?: string): T {
  if (event.type === "post.updated") {
    return event.data.id === post.id ? mergeUpdate(post, event.data, myId) : post;
  }
  if (event.type === "post.created" || event.type === "post.deleted") return post;
  if (event.data.post_id !== post.id) return post;

  switch (event.type) {
    case "post.like":
      return { ...post, like_count: event.data.like_count };
    case "post.rsvp":
      return { ...post, rsvp_count: event.data.rsvp_count, rsvp_full: event.data.rsvp_full };
    case "post.poll_vote": {
      const counts = new Map(event.data.options.map((o) => [o.id, o.vote_count]));
      return {
        ...post,
        poll_options: post.poll_options.map((o) => ({
          ...o,
          vote_count: counts.get(o.id) ?? o.vote_count,
        })),
      };
    }
    case "comment.created":
    case "comment.deleted":
      return { ...post, comment_count: event.data.comment_count };
  }
}

/** Add an own comment unless its live echo already did. */
export function upsertComment(post: PostDetail, comment: Comment): Partial<PostDetail> {
  if (post.comments.some((c) => c.id === comment.id)) {
    return { comments: post.comments.map((c) => (c.id === comment.id ? comment : c)) };
  }
  return { comments: [...post.comments, comment], comment_count: post.comment_count + 1 };
}
