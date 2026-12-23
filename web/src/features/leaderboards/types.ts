export type StatName =
  | "followers"
  | "daje"
  | "posts"
  | "comments"
  | "wallet"
  | "cluster"
  | "level"
  | "correction";

export interface Standing {
  rank: number; // 1-based
  value: number;
}

/** One leaderboard entry: a count, points, a level, or seconds of cluster time. */
export interface StatRow {
  login: string;
  display_name: string | null;
  avatar_url: string | null;
  value: number;
}

export interface StudentStats extends Record<StatName, StatRow[]> {
  /** login → ranking → place, for every listed student and the caller. */
  standings: Record<string, Partial<Record<StatName, Standing>>>;
  ranked: Partial<Record<StatName, number>>; // students in each ranking
  intra_ready: boolean; // false until the first 42 snapshot is built
  intra_updated_at: string | null;
}
