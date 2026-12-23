import type { Metadata } from "next";

import { Feed } from "@/features/board/components/feed";
import { Hero } from "@/features/board/components/hero";

export const metadata: Metadata = { alternates: { canonical: "/" } };

/** La Bacheca: the student feed. */
export default function BoardPage() {
  return (
    <>
      <Hero />
      <Feed />
    </>
  );
}
