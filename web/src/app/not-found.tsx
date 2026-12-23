import type { Metadata } from "next";

import { NotFoundContent } from "@/shared/layout/not-found-content";
import { SITE_NAME } from "@/shared/lib/site";

export const metadata: Metadata = {
  title: `404 — Pagina nun trovata · ${SITE_NAME}`,
};

/** Themed 404. Renders inside the app frame for logged-in students. */
export default function NotFound() {
  return <NotFoundContent />;
}
