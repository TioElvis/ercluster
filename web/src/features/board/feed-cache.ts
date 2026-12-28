import type { Post, PostCategory } from "./types";

export type PostPatch = Partial<Post>;

export interface FeedSnapshot {
  userId: string;
  posts: Post[];
  categories: Set<PostCategory>;
  pollsOnly: boolean;
  search: string;
  q: string;
  cursor: string | null;
  hasMore: boolean;
  scrollY: number;
}

// The feed as it was left to open a post, tied to that history entry: only going
// back to it restores it (then refreshed quietly), a fresh visit reloads.
let saved: { key: number; snapshot: FeedSnapshot } | null = null;

export function saveFeed(snapshot: FeedSnapshot) {
  const key = Date.now();
  saved = { key, snapshot };
  window.history.replaceState({ ...window.history.state, feedKey: key }, "");
}

export function restoreFeed(userId: string | undefined): FeedSnapshot | null {
  if (typeof window === "undefined" || !saved) return null;
  if (window.history.state?.feedKey !== saved.key) return null;
  return saved.snapshot.userId === userId ? saved.snapshot : null;
}

/** Makes going back reload the feed instead of restoring it. */
export function clearSavedFeed() {
  saved = null;
}

/** Carry what happened on the post page back to the saved feed. */
export function patchSavedPost(id: string, patch: PostPatch) {
  if (!saved) return;
  const posts = saved.snapshot.posts.map((p) => (p.id === id ? { ...p, ...patch } : p));
  saved.snapshot = { ...saved.snapshot, posts };
}

export function removeSavedPost(id: string) {
  if (!saved) return;
  const posts = saved.snapshot.posts.filter((p) => p.id !== id);
  saved.snapshot = { ...saved.snapshot, posts };
}
