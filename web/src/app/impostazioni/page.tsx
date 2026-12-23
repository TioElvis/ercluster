import type { Metadata } from "next";

import { SettingsView } from "@/features/settings/components/settings-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Theme, language and app install. */
export default function Page() {
  return <SettingsView />;
}
