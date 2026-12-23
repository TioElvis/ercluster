import { request } from "@/shared/lib/api";
import type { EventAttendee, EventItem, InterestState } from "./types";

export const eventsApi = {
  // no-store: the browser would keep the old sign-up state for a minute.
  list: () => request<EventItem[]>("/events", { cache: "no-store" }),
  /** Checked on 42, so slower than the list. */
  registrations: () =>
    request<{ event_ids: number[] }>("/events/registrations", { cache: "no-store" }),
  attendees: (eventId: number) =>
    request<EventAttendee[]>(`/events/${eventId}/attendees`, { cache: "no-store" }),
  toggleInterest: (eventId: number) =>
    request<InterestState>(`/events/${eventId}/interest`, { method: "POST" }),
};
