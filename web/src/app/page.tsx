"use client";

import { useI18n } from "@/shared/providers/i18n-provider";
import { useTheme } from "@/shared/providers/theme-provider";

const BUTTON =
  "border border-[var(--border)] bg-[var(--surface)] px-4 py-2 font-mono text-sm [border-radius:var(--radius-button)] retro-shadow-sm";

/** Placeholder to try themes and languages until the real screens are ported. */
export default function HomePage() {
  const { theme, toggleTheme } = useTheme();
  const { t, toggleLang, lang } = useI18n();

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="font-display text-3xl font-bold">ercluster</h1>
      <p>{t("community")}</p>
      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" className={BUTTON} onClick={toggleTheme}>
          {theme}
        </button>
        <button type="button" className={BUTTON} onClick={toggleLang}>
          {lang.toUpperCase()}
        </button>
      </div>
    </main>
  );
}
