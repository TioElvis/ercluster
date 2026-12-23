import type { UserPublic } from "@/features/users/types";

export interface UserMe extends UserPublic {
  has_funny_avatar: boolean;
}
