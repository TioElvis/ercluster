export interface EventItem {
  id: number;
  name: string | null;
  description: string | null;
  location: string | null;
  kind: string | null;
  begin_at: string | null;
  end_at: string | null;
  max_people: number | null;
  nbr_subscribers: number | null;
  internal: boolean;
  interested: boolean;
  interest_count: number;
}

/** A student registered to an event, as reported live by the intra. */
export interface EventAttendee {
  login: string;
  display_name: string | null;
  avatar_url: string | null;
}

export interface InterestState {
  interested: boolean;
  interest_count: number;
}

/** Live sign-up count of an event. */
export interface EventInterestEvent {
  type: "event.interest";
  data: { event_id: number; interest_count: number };
}
