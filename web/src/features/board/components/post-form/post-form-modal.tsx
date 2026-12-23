"use client";

import * as React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";

import { DialogContent } from "@/shared/ui/dialog";
import { Button } from "@/shared/ui/button";
import { Input, Textarea } from "@/shared/ui/input";
import { CATEGORIES } from "@/features/board/categories";
import { useI18n } from "@/shared/providers/i18n-provider";
import type { PollMode, Post, PostCategory, PostType } from "@/features/board/types";
import { LoadingText } from "@/shared/ui/loading-text";
import { chipClass } from "./chip-class";
import { PollFields } from "./poll-fields";
import { usePollDraft } from "./use-poll-draft";

export interface PostFormValues {
  title: string;
  content: string;
  category: PostCategory;
  postType: PostType;
  maxParticipants: number | null;
  pollMode: PollMode;
  pollMulti: boolean;
  options: string[];
  participate: boolean;
}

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
  const [title, setTitle] = React.useState("");
  const [content, setContent] = React.useState("");
  const [category, setCategory] = React.useState<PostCategory>("studio");
  const [postType, setPostType] = React.useState<PostType>("post");
  const poll = usePollDraft();
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const { t } = useI18n();

  const isEditing = editing != null;
  const isPoll = postType === "poll";
  const isCercoTeam = category === "cerco_team";
  const minParticipants = isEditing ? (editing?.rsvp_count ?? 0) : 0;

  const { reset: resetPoll } = poll;
  React.useEffect(() => {
    if (open) {
      setTitle(editing?.title ?? "");
      setContent(editing?.content ?? "");
      setCategory(editing?.category ?? "studio");
      setPostType(editing?.post_type ?? "post");
      resetPoll(editing);
      setError(null);
    }
  }, [open, editing, resetPoll]);

  const { pollMode, pollMulti, participate, options } = poll;
  const isOptions = isPoll && pollMode === "options";
  const isAttendance = isPoll && pollMode === "attendance";

  function computeMaxParticipants(): number | null {
    if (postType === "post" || isOptions) return null;
    if (isCercoTeam) return poll.cercoMax;
    return poll.capMode === "unlimited" ? null : Math.max(1, poll.customMax);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) {
      setError(t("postForm.errEmpty"));
      return;
    }
    const trimmedOptions = options.map((o) => o.trim()).filter(Boolean);
    if (isOptions && !isEditing) {
      const distinct = new Set(trimmedOptions.map((o) => o.toLowerCase()));
      if (trimmedOptions.length < 2 || distinct.size < 2) {
        setError(t("postForm.errOptions"));
        return;
      }
    }
    if (isAttendance) {
      const maxp = computeMaxParticipants();
      if (maxp != null && maxp < minParticipants) {
        setError(t("postForm.errBelow", { n: minParticipants }));
        return;
      }
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        title: title.trim(),
        content: content.trim(),
        category,
        postType,
        maxParticipants: computeMaxParticipants(),
        pollMode: isPoll ? pollMode : "attendance",
        pollMulti: isOptions ? pollMulti : false,
        options: isOptions && !isEditing ? trimmedOptions : [],
        participate: isAttendance ? participate : true,
      });
      onOpenChange(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("postForm.errGeneric"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogContent
        title={isEditing ? t("postForm.titleEdit") : t("postForm.titleNew")}
        barTitle={isEditing ? t("postForm.barEdit") : t("postForm.barNew")}
      >
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {/* Type selector — only when creating (type is fixed after creation). */}
          {!isEditing && (
            <div>
              <label className="mb-1 block font-mono text-xs text-[var(--text-muted)]">
                {t("postForm.typeLabel")}
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPostType("post")}
                  aria-pressed={!isPoll}
                  className={chipClass(!isPoll)}
                >
                  {t("postForm.typePost")}
                </button>
                <button
                  type="button"
                  onClick={() => setPostType("poll")}
                  aria-pressed={isPoll}
                  title={t("postForm.typeSondaggioTitle")}
                  className={chipClass(isPoll)}
                >
                  {t("postForm.typeSondaggio")}
                </button>
              </div>
            </div>
          )}

          <div>
            <label htmlFor="post-title" className="mb-1 block font-mono text-xs text-[var(--text-muted)]">
              {t("postForm.titleLabel")}
            </label>
            <Input
              id="post-title"
              name="title"
              autoComplete="off"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={140}
              placeholder={t("postForm.titlePlaceholder")}
              required
            />
          </div>

          <div>
            <label htmlFor="post-content" className="mb-1 block font-mono text-xs text-[var(--text-muted)]">
              {t("postForm.msgLabel")}
            </label>
            <Textarea
              id="post-content"
              name="content"
              autoComplete="off"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              maxLength={4000}
              rows={5}
              placeholder={t("postForm.msgPlaceholder")}
            />
          </div>

          <div>
            <label className="mb-1 block font-mono text-xs text-[var(--text-muted)]">
              {t("postForm.categoryLabel")}
            </label>
            <div className="flex flex-wrap gap-2">
              {CATEGORIES.map((c) => (
                <button
                  key={c.slug}
                  type="button"
                  onClick={() => setCategory(c.slug)}
                  aria-pressed={category === c.slug}
                  title={t(`catHint.${c.slug}`)}
                  className={chipClass(category === c.slug)}
                >
                  {t(`cat.${c.slug}`)}
                </button>
              ))}
            </div>
          </div>

          {isPoll && (
            <PollFields
              draft={poll}
              isEditing={isEditing}
              isCercoTeam={isCercoTeam}
              minParticipants={minParticipants}
            />
          )}

          {error && (
            <p className="font-mono text-xs text-[var(--primary)]" role="alert">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>
              {t("common.cancel")}
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? <LoadingText>{t("common.sending")}</LoadingText> : isEditing ? t("common.save") : t("common.publish")}
            </Button>
          </div>
        </form>
      </DialogContent>
    </DialogPrimitive.Root>
  );
}
