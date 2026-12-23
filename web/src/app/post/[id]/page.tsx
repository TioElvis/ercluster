import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { PostView } from "@/features/board/components/post-view";
import { SITE_URL } from "@/shared/lib/env";
import { OG_IMAGES, SITE_NAME } from "@/shared/lib/site";

/** Post ids are UUIDs: anything else is a dead link, no need to ask the API. */
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * A shared post link gets its own preview text. Posts are login-only, so nothing
 * about the post itself is exposed: just a generic card.
 */
export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  if (!UUID_RE.test(id)) return {};

  const title = `Un messaggio su ${SITE_NAME}`;
  const description =
    "Qualcuno ha condiviso un messaggio dalla Bacheca. Accedi co' 42 e dai 'n'occhiata. Siamo una community di Roma.";
  const url = new URL(`/post/${id}`, SITE_URL).toString();
  return {
    title,
    description,
    robots: { index: false },
    alternates: { canonical: url },
    openGraph: {
      type: "website",
      locale: "it_IT",
      siteName: SITE_NAME,
      title,
      description,
      url,
      images: OG_IMAGES,
    },
    twitter: { card: "summary_large_image", title, description, images: [OG_IMAGES[0]!.url] },
  };
}

export default async function PostPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!UUID_RE.test(id)) notFound();
  return <PostView key={id} postId={id} />;
}
