import { SITE_URL } from "./env";

export const SITE_NAME = "ercluster";
export const SITE_TITLE = "ercluster — Siamo una community di Roma";
export const SITE_DESCRIPTION =
  "Siamo una community di Roma: la Bacheca, eventi e club degli studenti di 42 Roma. Codice, peer learning e 'na birra dopo er push.";

/** The domain as shown on the preview cards. */
export const SITE_HOST = new URL(SITE_URL).host;

/**
 * Link-preview cards (WhatsApp, LinkedIn, X): wide first, square second. Next
 * replaces (never merges) `openGraph`/`twitter` per route, so every route that
 * sets them must reuse these.
 */
export const OG_IMAGES = [
  { url: "/og.png", width: 1200, height: 630, alt: SITE_TITLE },
  { url: "/og-square.png", width: 800, height: 800, alt: SITE_TITLE },
];
