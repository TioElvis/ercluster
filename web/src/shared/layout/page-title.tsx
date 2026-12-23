"use client";

import { usePathname } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { MENU_LINKS } from "@/shared/layout/menu-links";
import { useGoBack } from "@/shared/lib/use-go-back";
import { useAuth } from "@/features/auth/components/auth-provider";
import { useI18n } from "@/shared/providers/i18n-provider";

const TITLE_KEYS: Record<string, string> = {
  "/": "nav.bacheca",
  "/post/nuovo": "postForm.titleNew",
  "/eventi": "nav.eventi",
  "/studenti": "nav.studenti",
  "/classifiche": "nav.classifiche",
  "/club": "nav.club",
  "/staff": "nav.staff",
  "/materiale": "nav.materiale",
  "/archivio": "nav.archivio",
  "/menu": "nav.menu",
  "/about": "nav.about",
  "/notifiche": "notifications.title",
  "/impostazioni": "settings.title",
};

/** Current page title, shown in the top bar of the compact layout, with a back
 * button on posts, on other students' profiles and on the pages reached from the
 * Menu or the bell. */
export function PageTitle() {
  const pathname = usePathname();
  const { t } = useI18n();
  const { user } = useAuth();
  const fromMenu = MENU_LINKS.some((item) => item.href === pathname);
  const goBack = useGoBack(fromMenu ? "/menu" : "/");
  const hasBack =
    fromMenu ||
    pathname === "/notifiche" ||
    pathname.startsWith("/post/") ||
    // Your own profile is a bottom bar tab: nothing to go back from.
    (pathname.startsWith("/u/") && pathname !== `/u/${user?.login}`);

  const key =
    TITLE_KEYS[pathname] ??
    (pathname.startsWith("/post/")
      ? "nav.post"
      : pathname.startsWith("/u/")
        ? "nav.profile"
        : "notFound.title");

  return (
    <div className="flex min-w-0 items-center gap-2 desktop:hidden">
      {hasBack && (
        <button
          type="button"
          onClick={goBack}
          aria-label={t("profile.back")}
          className="-ml-2 flex h-9 w-9 shrink-0 items-center justify-center"
        >
          <ArrowLeft className="h-5 w-5" aria-hidden />
        </button>
      )}
      <h1 className="min-w-0 truncate font-display text-xl font-bold">{t(key)}</h1>
    </div>
  );
}
