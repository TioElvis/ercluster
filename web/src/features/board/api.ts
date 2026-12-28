import type { UserPublic } from "@/features/users/types";
import { request } from "@/shared/lib/api";
import type {
  Comment,
  LikeState,
  PollMode,
  PollState,
  PostCategory,
  PostDetail,
  PostPage,
  PostType,
  RsvpState,
} from "./types";

export const boardApi = {
  listPosts: (
    opts: {
      categories?: PostCategory[];
      postType?: PostType;
      q?: string;
      cursor?: string | null;
      limit?: number;
    } = {},
  ) => {
    const p = new URLSearchParams();
    // Repeat ?category= for each selected category (any-of multi-select).
    opts.categories?.forEach((c) => p.append("category", c));
    if (opts.postType) p.set("post_type", opts.postType);
    if (opts.q) p.set("q", opts.q);
    if (opts.cursor != null) p.set("cursor", opts.cursor);
    if (opts.limit != null) p.set("limit", String(opts.limit));
    const qs = p.toString();
    return request<PostPage>(`/posts${qs ? `?${qs}` : ""}`);
  },
  getPost: (id: string) => request<PostDetail>(`/posts/${id}`),
  createPost: (body: {
    title: string | null;
    content: string;
    category: PostCategory;
    post_type: PostType;
    max_participants?: number | null;
    poll_mode?: PollMode;
    poll_multi?: boolean;
    poll_public?: boolean;
    options?: string[];
    participate?: boolean;
  }) => request<PostDetail>("/posts", { method: "POST", body: JSON.stringify(body) }),
  updatePost: (
    id: string,
    body: {
      title?: string | null;
      content?: string;
      category?: PostCategory;
      max_participants?: number | null;
    },
  ) => request<PostDetail>(`/posts/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deletePost: (id: string) => request<void>(`/posts/${id}`, { method: "DELETE" }),
  toggleLike: (id: string) => request<LikeState>(`/posts/${id}/like`, { method: "POST" }),
  toggleRsvp: (id: string) => request<RsvpState>(`/posts/${id}/rsvp`, { method: "POST" }),
  listAttendees: (id: string) => request<UserPublic[]>(`/posts/${id}/attendees`),
  listVoters: (postId: string, optionId: string) =>
    request<UserPublic[]>(`/posts/${postId}/poll/options/${optionId}/voters`),
  votePoll: (postId: string, optionId: string) =>
    request<PollState>(`/posts/${postId}/poll/vote`, {
      method: "POST",
      body: JSON.stringify({ option_id: optionId }),
    }),
  addComment: (postId: string, content: string, parentId?: string | null) =>
    request<Comment>(`/posts/${postId}/comments`, {
      method: "POST",
      body: JSON.stringify({ content, parent_id: parentId ?? null }),
    }),
  deleteComment: (commentId: string) =>
    request<void>(`/comments/${commentId}`, { method: "DELETE" }),
};
