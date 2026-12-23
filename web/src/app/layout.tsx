import type { Metadata, Viewport } from "next";

import "@/styles/globals.css";
import { SITE_URL } from "@/shared/lib/env";
import { OG_IMAGES, SITE_DESCRIPTION, SITE_NAME, SITE_TITLE } from "@/shared/lib/site";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: SITE_TITLE,
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  // The favicon is src/app/favicon.ico, which Next links by itself.
  icons: { apple: "/icons/apple-touch-icon.png" },
  appleWebApp: { capable: true, title: SITE_NAME },
  keywords: [SITE_NAME, "community Roma", "42 Roma", "eventi 42 Roma", "peer learning"],
  openGraph: {
    type: "website",
    locale: "it_IT",
    siteName: SITE_NAME,
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    images: OG_IMAGES,
  },
  twitter: { card: "summary_large_image", images: [OG_IMAGES[0]!.url] },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0b0d0e",
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="it" data-theme="classic" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
