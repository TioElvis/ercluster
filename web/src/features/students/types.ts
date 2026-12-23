import type { UserPublic } from "@/features/users/types";

/** A search suggestion: an app student, or someone only on the intra. */
export interface StudentPreview {
  login: string;
  display_name: string | null;
  avatar_url: string | null;
  in_app: boolean;
}

export interface StudentPage {
  items: UserPublic[];
  total: number;
  page: number;
  pages: number;
}
