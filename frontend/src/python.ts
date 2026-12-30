import type { Drill } from "./api";
import type { Policy } from "./policy";

/** Puts the settings of the page into the constants at the top of client.py. */
export function fillIn(source: string, policy: Policy, url: string, drill: Drill): string {
  const constants: Record<string, string> = {
    URL: JSON.stringify(url),
    CLIENTS: String(drill.clients),
    TRIES: String(policy.tries),
    TIMEOUT: policy.timeout ? decimal(policy.timeout) : "None",
    FIRST_WAIT: decimal(policy.wait),
    DOUBLES: bool(policy.doubles),
    JITTER: bool(policy.jitter),
    OBEYS_RETRY_AFTER: bool(policy.retryAfter),
    RETRIES_EVERYTHING: bool(!policy.givesUp),
    READS_BODY: bool(policy.readsBody),
    SENDS_KEY: bool(policy.key),
  };
  return source.replace(/^([A-Z_]+) = .*$/gm, (line, name: string) =>
    name in constants ? `${name} = ${constants[name]}` : line,
  );
}

const bool = (value: boolean) => (value ? "True" : "False");
const decimal = (value: number) => (Number.isInteger(value) ? value.toFixed(1) : String(value));
