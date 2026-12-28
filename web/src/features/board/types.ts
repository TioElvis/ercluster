import type { UserPublic } from "@/features/users/types";

export type PostCategory =
  | "studio"
  | "cerco_team"
  | "evento_casuale"
  | "mercatino"
  | "off_topic";

export type PostType = "post" | "poll";

export type PollMode = "attendance" | "options";

export interface PollOption {
  id: string;
  text: string;
  vote_count: number;
  voted_by_me: boolean;
}

export interface PollState {
  post_id: string;
  options: PollOption[];
}

export interface Comment {
  id: string;
  content: string;
  created_at: string;
  author: UserPublic;
  is_mine: boolean;
  parent_id: string | null;
  /** Login this comment replies to (for the @ref); null if none. */
  reply_to: string | null;
}

export interface Post {
  id: string;
  title: string | null;
  content: string;
  category: PostCategory;
  post_type: PostType;
  max_participants: number | null;
  poll_mode: PollMode;
  poll_multi: boolean;
  /** Who sees the names: everyone or the author. Null on polls older than the choice. */
  poll_public: boolean | null;
  poll_options: PollOption[];
  created_at: string;
  updated_at: string;
  author: UserPublic;
  like_count: number;
  comment_count: number;
  liked_by_me: boolean;
  is_mine: boolean;
  rsvp_count: number;
  rsvp_full: boolean;
  joined_by_me: boolean;
}

export interface PostDetail extends Post {
  comments: Comment[];
}

export interface PostPage {
  items: Post[];
  next_cursor: string | null;
}

export interface LikeState {
  liked: boolean;
  like_count: number;
}

export interface RsvpState {
  joined: boolean;
  rsvp_count: number;
  rsvp_full: boolean;
}

/** The board's live events. They never carry one viewer's flags. */
export type BoardEvent =
  | { type: "post.created"; data: PostDetail }
  | { type: "post.updated"; data: PostDetail }
  | { type: "post.deleted"; data: { id: string } }
  | { type: "post.like"; data: { post_id: string; like_count: number } }
  | { type: "post.rsvp"; data: { post_id: string; rsvp_count: number; rsvp_full: boolean } }
  | {
      type: "post.poll_vote";
      data: { post_id: string; options: { id: string; vote_count: number }[] };
    }
  | { type: "comment.created"; data: { post_id: string; comment_count: number; comment: Comment } }
  | {
      type: "comment.deleted";
      data: { post_id: string; comment_id: string; comment_count: number };
    };
