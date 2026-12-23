/** Envelope of `/ws` messages. Each feature narrows `data` by `type`. */
export interface RealtimeEvent {
  type: string;
  data: unknown;
}
