import type { Metadata } from "next";

import { MenuView } from "@/shared/layout/menu-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Sections that don't fit on the compact bottom bar. */
export default function Page() {
  return <MenuView />;
}
