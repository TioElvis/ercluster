"use client";

import { SectionHeading } from "@/shared/layout/section-heading";
import { SettingsPanel } from "@/features/settings/components/settings-panel";
import { Window, WindowBar } from "@/shared/ui/card";
import { useI18n } from "@/shared/providers/i18n-provider";

export function SettingsView() {
  const { t } = useI18n();

  return (
    <section className="mx-auto max-w-2xl">
      <SectionHeading label={t("settings.title")} />
      <Window className="retro-shadow">
        <WindowBar title={t("settings.bar")} />
        <div className="p-4">
          <SettingsPanel />
        </div>
      </Window>
    </section>
  );
}
