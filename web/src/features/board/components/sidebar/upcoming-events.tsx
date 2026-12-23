"use client";

import * as React from "react";
import Link from "next/link";

import { eventsApi } from "@/features/events/api";
import { EventDetailModal } from "@/features/events/components/event-detail-modal";
import type { EventItem } from "@/features/events/types";
import { Window, WindowBar } from "@/shared/ui/card";
import { Skeleton } from "@/shared/ui/skeleton";
import { dateBlock } from "@/shared/lib/time";
import { useI18n } from "@/shared/providers/i18n-provider";

export function UpcomingEvents() {
  const { t, lang } = useI18n();
  const [events, setEvents] = React.useState<EventItem[] | null>(null);
  const [failed, setFailed] = React.useState(false);
  const [selected, setSelected] = React.useState<EventItem | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    eventsApi
      .list()
      .then((list) => {
        if (!cancelled) setEvents(list.slice(0, 3));
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <>
    <Window className="retro-shadow">
      <WindowBar title={t("sidebar.eventsBar")} />
      <div className="flex flex-col gap-2 p-3">
        {events === null && !failed && (
          <>
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </>
        )}
        {failed && (
          <p className="font-mono text-xs text-[var(--text-muted)]">{t("sidebar.eventsFailed")}</p>
        )}
        {events && events.length === 0 && (
          <p className="font-mono text-xs text-[var(--text-muted)]">{t("sidebar.eventsEmpty")}</p>
        )}
        {events?.map((ev) => {
          const d = dateBlock(ev.begin_at, lang);
          return (
            <button
              key={ev.id}
              type="button"
              onClick={() => setSelected(ev)}
              aria-label={t("sidebar.openEvent", { name: ev.name ?? t("sidebar.eventFallback") })}
              className="flex w-full items-center gap-3 border border-[var(--border-subtle)] p-2 text-left transition-colors hover:border-[var(--border)] hover:bg-[var(--surface-2)] rounded-[var(--radius-inner)]"
            >
              <div className="flex w-11 shrink-0 flex-col items-center border border-[var(--border)] bg-[var(--surface-2)] py-1 rounded-[var(--radius-inner)]">
                <span className="font-display text-base font-bold leading-none">{d.day}</span>
                <span className="font-mono text-[9px] text-[var(--text-muted)]">{d.month}</span>
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate font-mono text-xs font-bold">
                  {ev.name ?? t("sidebar.eventFallback")}
                </div>
                <div className="truncate font-mono text-[11px] text-[var(--text-muted)]">
                  {ev.location ?? "42 Roma"}
                </div>
              </div>
            </button>
          );
        })}
        <Link
          href="/eventi"
          className="mt-1 text-center font-mono text-xs text-[var(--primary)] hover:underline"
        >
          {t("sidebar.allEvents")}
        </Link>
      </div>
    </Window>
    <EventDetailModal
      event={selected}
      onOpenChange={(open) => !open && setSelected(null)}
      onInterestChange={(id, state) => {
        setEvents((prev) =>
          prev
            ? prev.map((e) =>
                e.id === id
                  ? { ...e, interested: state.interested, interest_count: state.interest_count }
                  : e,
              )
            : prev,
        );
        setSelected((s) =>
          s && s.id === id
            ? { ...s, interested: state.interested, interest_count: state.interest_count }
            : s,
        );
      }}
    />
    </>
  );
}
