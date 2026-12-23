import type { Metadata } from "next";

import { ContentBrowser } from "@/features/content/components/content-browser";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Materiale didattico shared by students. */
export default function Page() {
  return (
    <ContentBrowser
      section="material"
      labelKey="materiale.label"
      descKey="materiale.desc"
      bar="MATERIALE.REPO"
    />
  );
}
