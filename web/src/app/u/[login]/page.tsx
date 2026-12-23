import type { Metadata } from "next";

import { ProfileView } from "@/features/profiles/components/profile-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** A student's profile (own or another student). */
export default async function ProfilePage({
  params,
}: {
  params: Promise<{ login: string }>;
}) {
  const { login } = await params;
  return <ProfileView login={decodeURIComponent(login)} />;
}
