"use client";

import { SectionHeading } from "@/shared/layout/section-heading";
import { useI18n } from "@/shared/providers/i18n-provider";

/** Temporary home, until the board is ported. */
export function BoardPlaceholder() {
  const { t } = useI18n();
  return (
    <section>
      <SectionHeading label={t("nav.bacheca")} desc={t("community")} />
    </section>
  );
}
