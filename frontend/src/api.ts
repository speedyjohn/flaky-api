export interface Drill {
  slug: string;
  title: string;
  story: string;
  lesson: string;
  clients: number;
}

export interface Call {
  number: number;
  client: string;
  arrived: number;
  left: number | null;
  status: number | null;
  note: string;
  hung_up: boolean;
  booked: boolean;
  served: boolean;
}

export interface Zone {
  start: number;
  end: number;
  label: string;
}

export interface Snapshot {
  drill: string;
  state: "waiting" | "running" | "passed" | "failed";
  clock: number;
  /** performance.now() when it came in, so the clock can go on from there. */
  receivedAt: number;
  checks: { text: string; ok: boolean | null }[];
  zones: Zone[];
  calls: Call[];
}

export async function loadDrills(): Promise<Drill[]> {
  return (await load("/api/drills")).json() as Promise<Drill[]>;
}

export async function loadPythonClient(): Promise<string> {
  return (await load("/api/client.py")).text();
}

async function load(url: string): Promise<Response> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} answered ${response.status}.`);
  return response;
}

export const orderUrl = (bakery: string, drill: string) =>
  new URL(`/api/${bakery}/${drill}/orders`, location.href).href;

export async function startOver(bakery: string, drill: string, signal: AbortSignal): Promise<void> {
  await fetch(`/api/${bakery}/${drill}`, { method: "DELETE", signal });
}

export async function finish(bakery: string, drill: string, signal: AbortSignal): Promise<void> {
  await fetch(`/api/${bakery}/${drill}/verdict`, { method: "POST", signal });
}

export function watch(
  bakery: string,
  onSnapshot: (snapshot: Snapshot) => void,
  onLine: (isUp: boolean) => void,
): EventSource {
  const events = new EventSource(`/api/${bakery}/events`);
  events.onopen = () => onLine(true);
  events.onerror = () => onLine(false);
  events.onmessage = ({ data }) =>
    onSnapshot({ ...(JSON.parse(data as string) as Snapshot), receivedAt: performance.now() });
  return events;
}
