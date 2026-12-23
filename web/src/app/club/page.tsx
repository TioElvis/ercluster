import type { Metadata } from "next";

import { ClubComingSoon } from "@/features/club/components/coming-soon";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Club: coming soon. */
export default function Page() {
  return <ClubComingSoon />;
}
