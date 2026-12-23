"use client";

import { Window, WindowBar } from "@/shared/ui/card";
import { boardApi } from "@/features/board/api";
import { clearSavedFeed } from "@/features/board/feed-cache";
import { useGoBack } from "@/shared/lib/use-go-back";
import { useI18n } from "@/shared/providers/i18n-provider";
import { toPostBody } from "./post-body";
import { PostForm } from "./post-form";

/** Writing a new post on its own page (/post/nuovo), used by the compact layout. */
export function NewPostView() {
  const { t } = useI18n();
  const goBack = useGoBack();

  return (
    <div className="mx-auto w-full max-w-lg">
      <Window className="retro-shadow">
        <WindowBar title={t("postForm.barNew")} />
        <div className="p-5">
          {/* The compact layout shows the title in the top bar. */}
          <h2 className="mb-4 font-display text-lg compact:hidden">{t("postForm.titleNew")}</h2>
          <PostForm
            editing={null}
            onSubmit={async (values) => {
              await boardApi.createPost(toPostBody(values));
            }}
            // The Bacheca reloads, so the new post is on top.
            onDone={() => {
              clearSavedFeed();
              goBack();
            }}
            onCancel={goBack}
          />
        </div>
      </Window>
    </div>
  );
}
