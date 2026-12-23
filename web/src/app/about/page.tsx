import type { Metadata } from "next";

import { AboutView } from "@/shared/layout/about-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** What the portal is. */
export default function Page() {
  return <AboutView />;
}
