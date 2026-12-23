import { request } from "@/shared/lib/api";
import type { StudentStats } from "./types";

export const leaderboardsApi = {
  // no-store: polled while the first snapshot is being built.
  stats: () => request<StudentStats>("/students/stats", { cache: "no-store" }),
};
