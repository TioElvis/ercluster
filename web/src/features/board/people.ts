import type { Post } from "@/features/board/types";

/** Whether the viewer may read the names behind a poll. The server enforces it. */
export function canSeeNames(post: Post): boolean {
  if (post.poll_public === null) return post.poll_mode === "attendance";
  return post.poll_public || post.is_mine;
}

/** Whose names to list: the attendees of a post, or the voters of one option. */
export interface PeopleTarget {
  postId: string;
  optionId?: string;
  optionText?: string;
}
