import { request } from "@/shared/lib/api";
import type { EventAttendee, EventItem, InterestState } from "./types";

export const eventsApi = {
  list: () => request<EventItem[]>("/events"),
  // no-store: the browser caches it for a minute and it changes on sign-up.
  attendees: (eventId: number) =>
    request<EventAttendee[]>(`/events/${eventId}/attendees`, { cache: "no-store" }),
  toggleInterest: (eventId: number) =>
    request<InterestState>(`/events/${eventId}/interest`, { method: "POST" }),
};
