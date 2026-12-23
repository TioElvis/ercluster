import type { MetadataRoute } from "next";

import { SITE_URL } from "@/shared/lib/env";

/** Crawling stays open so that search engines can read each page's `noindex`. */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/" },
    sitemap: new URL("/sitemap.xml", SITE_URL).toString(),
  };
}
