export interface Policy {
  tries: number;
  /** Seconds, 0 waits forever. */
  timeout: number;
  /** Seconds before the second try, 0 tries again at once. */
  wait: number;
  doubles: boolean;
  jitter: boolean;
  retryAfter: boolean;
  givesUp: boolean;
  readsBody: boolean;
  key: boolean;
}

/** What people usually write first. */
export const FIRST_DRAFT: Policy = {
  tries: 5,
  timeout: 0,
  wait: 0.5,
  doubles: false,
  jitter: false,
  retryAfter: false,
  givesUp: false,
  readsBody: false,
  key: false,
};

export const CHOICES = {
  tries: [1, 3, 5, 10],
  timeout: [0, 0.5, 2, 10],
  wait: [0, 0.1, 0.5, 1],
} as const;

export const SWITCHES = ["doubles", "jitter", "retryAfter", "givesUp", "readsBody", "key"] as const;

export type Choice = keyof typeof CHOICES;
export type Switch = (typeof SWITCHES)[number];

const LONGEST_WAIT = 4;
const TEMPORARY = new Set([408, 429, 500, 502, 503, 504]);

export function backoff(policy: Policy, attempt: number, random = Math.random): number {
  const wait = policy.doubles ? Math.min(LONGEST_WAIT, policy.wait * 2 ** attempt) : policy.wait;
  return policy.jitter ? wait * (0.5 + random() / 2) : wait;
}

export function isWorthRetrying(policy: Policy, status: number): boolean {
  return !policy.givesUp || status < 400 || TEMPORARY.has(status);
}

/** Retry-After is a number of seconds or a date. The server's own clock says how far off the date is. */
export function secondsToWait(headers: Headers): number {
  const value = headers.get("retry-after") ?? "";
  if (/^\d+$/.test(value)) return Number(value);
  const now = Date.parse(headers.get("date") ?? "") || Date.now();
  return Math.max(0, (Date.parse(value) - now) / 1000) || 0;
}

/** Writes down only what differs from the first draft, so links stay short. */
export function toParams(policy: Policy): URLSearchParams {
  const params = new URLSearchParams();
  for (const name of Object.keys(CHOICES) as Choice[]) {
    if (policy[name] !== FIRST_DRAFT[name]) params.set(name, String(policy[name]));
  }
  for (const name of SWITCHES) if (policy[name]) params.set(name, "on");
  return params;
}

export function fromParams(params: URLSearchParams): Policy {
  const policy = { ...FIRST_DRAFT };
  for (const name of Object.keys(CHOICES) as Choice[]) {
    const value = Number(params.get(name) ?? NaN);
    if ((CHOICES[name] as readonly number[]).includes(value)) policy[name] = value;
  }
  for (const name of SWITCHES) policy[name] = params.get(name) === "on";
  return policy;
}
