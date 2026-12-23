/** A student as shown to other students. */
export interface UserPublic {
  id: string;
  login: string;
  display_name: string | null;
  avatar_url: string | null;
  campus: string | null;
}

export type AvatarStyle = "male" | "female" | "surprise";
