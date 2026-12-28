"use client";

import * as React from "react";

import { eventsApi } from "./api";
import type { EventItem, InterestState } from "./types";

/** The events list, shown as soon as it arrives, then the student's sign-ups:
 * `checking` is true until 42 has said which ones are theirs. */
export function useEvents(errorMessage: (err: unknown) => string) {
  const [events, setEvents] = React.useState<EventItem[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [checking, setChecking] = React.useState(true);
  const describe = React.useRef(errorMessage);
  describe.current = errorMessage;
  // Only the newest load may write; older answers are dropped.
  const latest = React.useRef({ run: 0 });

  const load = React.useCallback(async () => {
    const run = ++latest.current.run;
    setError(null);
    setEvents(null);
    setChecking(true);
    try {
      const list = await eventsApi.list();
      if (run !== latest.current.run) return;
      setEvents(list);
    } catch (err) {
      if (run === latest.current.run) setError(describe.current(err));
      return;
    }
    try {
      const mine = new Set((await eventsApi.registrations()).event_ids);
      if (run !== latest.current.run) return;
      setEvents((prev) => prev?.map((e) => ({ ...e, interested: mine.has(e.id) })) ?? prev);
    } catch {
      /* 42 can't say: keep the sign-ups the list came with. */
    }
    if (run === latest.current.run) setChecking(false);
  }, []);

  /** Reloads the shown list in place; a failure keeps it as it is. */
  const refresh = React.useCallback(async () => {
    const run = latest.current.run;
    try {
      const list = await eventsApi.list();
      const mine = await eventsApi
        .registrations()
        .then((r) => new Set(r.event_ids))
        .catch(() => null);
      if (run !== latest.current.run) return;
      setEvents((prev) => {
        if (!prev) return prev;
        const known = new Map(prev.map((e) => [e.id, e.interested]));
        return list.map((e) => ({
          ...e,
          interested: mine ? mine.has(e.id) : (known.get(e.id) ?? e.interested),
        }));
      });
    } catch {
      /* keep what is shown */
    }
  }, []);

  React.useEffect(() => {
    const loads = latest.current;
    void load();
    return () => {
      loads.run++;
    };
  }, [load]);

  const applyInterest = React.useCallback((id: number, state: InterestState) => {
    setEvents((prev) => prev?.map((e) => (e.id === id ? { ...e, ...state } : e)) ?? prev);
  }, []);

  return { events, setEvents, error, checking, load, refresh, applyInterest };
}
