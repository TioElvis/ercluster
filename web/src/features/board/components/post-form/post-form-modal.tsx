"use client";

import * as DialogPrimitive from "@radix-ui/react-dialog";

import { DialogContent } from "@/shared/ui/dialog";
import { useI18n } from "@/shared/providers/i18n-provider";
import type { Post } from "@/features/board/types";
import { PostForm, type PostFormValues } from "./post-form";

/** The post form in a dialog (new posts on wide screens, edits everywhere). */
export function PostFormModal({
  open,
  onOpenChange,
  editing,
  onSubmit,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editing: Post | null;
  onSubmit: (values: PostFormValues) => Promise<void>;
}) {
  const { t } = useI18n();
  const isEditing = editing != null;
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogContent
        title={isEditing ? t("postForm.titleEdit") : t("postForm.titleNew")}
        barTitle={isEditing ? t("postForm.barEdit") : t("postForm.barNew")}
      >
        <PostForm
          editing={editing}
          onSubmit={onSubmit}
          onDone={() => onOpenChange(false)}
          onCancel={() => onOpenChange(false)}
        />
      </DialogContent>
    </DialogPrimitive.Root>
  );
}
