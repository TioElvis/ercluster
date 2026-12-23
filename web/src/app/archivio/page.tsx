import type { Metadata } from "next";

import { ContentBrowser } from "@/features/content/components/content-browser";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Archivio: campus materials. */
export default function Page() {
  return (
    <ContentBrowser
      section="archive"
      labelKey="archivio.label"
      descKey="archivio.desc"
      bar="ARCHIVIO.DIR"
    />
  );
}
