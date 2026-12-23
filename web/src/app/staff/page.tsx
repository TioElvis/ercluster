import type { Metadata } from "next";

import { StaffContact } from "@/features/staff/components/staff-contact";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Staff: write to the campus staff with your own email client. */
export default function Page() {
  return <StaffContact />;
}
