import type { Metadata } from "next";

import { StudentStats } from "@/features/leaderboards/components/student-stats";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Classifiche: the students' leaderboards. */
export default function Page() {
  return <StudentStats />;
}
