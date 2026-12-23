import type { events as it } from "../it/events";

export const events: typeof it = {
  eventi: {
    label: "See you in Rome",
    desc: "The official 42 Roma campus events, fresh from the Intra.",
    error: "Don't panic! Events aren't available right now.",
    emptyTitle: "No events scheduled.",
    emptyHint: "No worries, something will come up sooner or later.",
    eventFallback: "42 Event",
    subscribers: "subscribed",
    details: "Details",
    openEvent: "Open details for {name}",
    nameFallback: "event",
    internal: "Internal 42",
    external: "External",
  },
  eventDetail: {
    titleFallback: "Event",
    dateTBD: "Date to be defined",
    subscribers: "subscribed",
    interested: "You're in!",
    interest: "I'm interested",
    noneYet: "Nobody signed up yet — break the ice!",
    showAttendees: "See who's signed up",
    hideAttendees: "Hide attendees",
    attendeesEmpty: "Nobody is registered on 42 yet.",
    attendeesError: "Couldn't read the attendees from 42.",
    subOne: "student signed up",
    subMany: "students signed up",
    errGeneric: "Something went wrong. Try again.",
  },
};
