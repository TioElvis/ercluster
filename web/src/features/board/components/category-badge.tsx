"use client";

import * as React from "react";
import { cn } from "@/shared/lib/utils";
import { categoryMeta } from "@/features/board/categories";
import { useI18n } from "@/shared/providers/i18n-provider";
import type { PostCategory } from "@/features/board/types";

/** A category badge whose colors come from theme-scoped CSS vars. */
export function CategoryBadge({
  category,
  className,
}: {
  category: PostCategory;
  className?: string;
}) {
  const { t } = useI18n();
  const meta = categoryMeta(category);
  return (
    <span className={cn("cat-badge", meta.colorClass, className)}>
      {t(`cat.${category}`)}
    </span>
  );
}
