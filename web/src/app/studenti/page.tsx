import type { Metadata } from "next";

import { StudentSearch } from "@/features/students/components/student-search";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Studenti: search other students and open their profile. */
export default function Page() {
  return <StudentSearch />;
}
