import type { Metadata } from "next";

import { NewPostView } from "@/features/board/components/post-form/new-post-view";

export const metadata: Metadata = {
  robots: { index: false },
};

/** Nuovo messaggio: the post form as a page. */
export default function Page() {
  return <NewPostView />;
}
