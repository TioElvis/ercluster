export interface ActivityStats {
  posts: number;
  comments: number;
  daje_received: number;
  rsvps: number;
}

export interface ProjectInfo {
  name: string;
  status: string;
  mark: number | null;
  validated: boolean | null;
}

export interface Intra42Info {
  level: number | null;
  grade: string | null;
  correction_point: number | null;
  wallet: number | null;
  location: string | null;
  pool: string | null;
  joined: string | null;
  projects: ProjectInfo[];
  achievements: string[];
  cluster_seconds: number | null;
  blackholed_at: string | null;
  blackholed: boolean;
}

export interface Profile {
  login: string;
  display_name: string | null;
  avatar_url: string | null;
  campus: string | null;
  is_me: boolean;
  activity: ActivityStats;
  intra: Intra42Info;
  followers: number;
  following: number;
  is_following: boolean;
  followable: boolean;
}
