import type { Call, Snapshot } from "./api";

export interface Lane {
  label: string;
  calls: Call[];
}

export interface Wait {
  lane: number;
  from: number;
  to: number;
}

/** One client gets a lane for every try. A crowd gets a lane for every client. */
export function lanesOf(calls: Call[], clients: number): Lane[] {
  if (clients === 1) return calls.map((call) => ({ label: String(call.number), calls: [call] }));
  const lanes = new Map<string, Call[]>();
  for (const call of calls) lanes.set(call.client, [...(lanes.get(call.client) ?? []), call]);
  return [...lanes]
    .sort(([a], [b]) => a.localeCompare(b, "en", { numeric: true }))
    .map(([label, own]) => ({ label, calls: own }));
}

/** The pauses between the tries of one client. */
export function waitsOf(calls: Call[]): Wait[] {
  return calls.slice(1).flatMap((call, index) => {
    const from = calls[index]!.left;
    return from !== null && call.arrived > from ? [{ lane: index + 1, from, to: call.arrived }] : [];
  });
}

/** How many seconds fit on the timeline. It leaves room to grow while the run goes on. */
export function spanOf(snapshot: Snapshot, clock: number): number {
  const isRunning = snapshot.state === "running";
  const ends = snapshot.calls.map((call) => call.left ?? clock);
  const last = Math.max(0, ...ends, ...snapshot.zones.map((zone) => zone.end), isRunning ? clock : 0);
  return Math.max(2, last * 1.08);
}

export function ticksOf(span: number, room: number): number[] {
  const step = [0.5, 1, 2, 5, 10, 20, 60].find((size) => span / size <= room) ?? 120;
  return Array.from({ length: Math.floor(span / step) + 1 }, (_, index) => index * step);
}
