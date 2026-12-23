import type { Metadata } from "next";

import { EventsGrid } from "@/features/events/components/events-grid";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Eventi: the official campus events, read from the intra. */
export default function Page() {
  return <EventsGrid />;
}
