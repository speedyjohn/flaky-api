import { backoff, isWorthRetrying, secondsToWait, type Policy } from "./policy";

/** Buys one croissant the way the policy says. The same thing in Python is backend/flakyapi/client.py. */
export async function order(
  url: string,
  policy: Policy,
  client: number,
  signal: AbortSignal,
): Promise<boolean> {
  const headers: Record<string, string> = { "X-Client": String(client) };
  if (policy.key) headers["Idempotency-Key"] = randomKey();

  for (let attempt = 0; attempt < policy.tries; attempt++) {
    let retryAfter = 0;
    try {
      const patience = policy.timeout ? [AbortSignal.timeout(policy.timeout * 1000)] : [];
      const response = await fetch(url, {
        method: "POST",
        headers,
        signal: AbortSignal.any([signal, ...patience]),
      });
      if (response.ok && (!policy.readsBody || (await hasCroissant(response)))) return true;
      if (!isWorthRetrying(policy, response.status)) return false;
      if (policy.retryAfter) retryAfter = secondsToWait(response.headers);
    } catch {
      signal.throwIfAborted();
    }
    if (attempt < policy.tries - 1) await sleep(Math.max(backoff(policy, attempt), retryAfter), signal);
  }
  return false;
}

async function hasCroissant(response: Response): Promise<boolean> {
  const text = await response.text();
  try {
    return (JSON.parse(text) as { item?: unknown }).item === "croissant";
  } catch {
    return false;
  }
}

function sleep(seconds: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    const stop = () => {
      clearTimeout(timer);
      reject(signal.reason as Error);
    };
    const timer = setTimeout(() => {
      signal.removeEventListener("abort", stop);
      resolve();
    }, seconds * 1000);
    signal.addEventListener("abort", stop, { once: true });
  });
}

/** crypto.randomUUID is missing on plain http, for example when a phone opens the page over Wi-Fi. */
export function randomKey(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(8)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
}
