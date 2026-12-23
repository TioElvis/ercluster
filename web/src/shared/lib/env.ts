/**
 * Public variables. next.config.ts guarantees they are set; each one must be
 * read by its full name, or Next can't inline it in the browser bundle.
 */
export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL!;
export const API_URL = process.env.NEXT_PUBLIC_API_URL!.replace(/\/$/, "");
export const STAFF_EMAIL = process.env.NEXT_PUBLIC_STAFF_EMAIL!;
