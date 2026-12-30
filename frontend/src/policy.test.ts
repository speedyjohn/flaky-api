import { describe, expect, it } from "vitest";
import { backoff, FIRST_DRAFT, fromParams, isWorthRetrying, secondsToWait, toParams } from "./policy";

describe("backoff", () => {
  it("stays the same without doubling", () => {
    expect([0, 1, 5].map((attempt) => backoff(FIRST_DRAFT, attempt))).toEqual([0.5, 0.5, 0.5]);
  });

  it("doubles up to four seconds", () => {
    const policy = { ...FIRST_DRAFT, doubles: true };
    expect([0, 1, 2, 3, 4].map((attempt) => backoff(policy, attempt))).toEqual([0.5, 1, 2, 4, 4]);
  });

  it("takes between half and all of the wait when it is random", () => {
    const policy = { ...FIRST_DRAFT, jitter: true };
    expect(backoff(policy, 0, () => 0)).toBe(0.25);
    expect(backoff(policy, 0, () => 1)).toBe(0.5);
  });
});

describe("secondsToWait", () => {
  const wait = (retryAfter: string, date = "Thu, 31 Dec 2026 10:00:00 GMT") =>
    secondsToWait(new Headers({ "retry-after": retryAfter, date }));

  it("reads seconds and dates", () => {
    expect(wait("2")).toBe(2);
    expect(wait("Thu, 31 Dec 2026 10:00:03 GMT")).toBe(3);
  });

  it("ignores the past and nonsense", () => {
    expect(wait("Thu, 31 Dec 2026 09:00:00 GMT")).toBe(0);
    expect(wait("soon")).toBe(0);
    expect(secondsToWait(new Headers())).toBe(0);
  });
});

it("gives up only on errors that will not go away", () => {
  const policy = { ...FIRST_DRAFT, givesUp: true };
  expect([402, 404, 422].some((status) => isWorthRetrying(policy, status))).toBe(false);
  expect([200, 408, 429, 503].every((status) => isWorthRetrying(policy, status))).toBe(true);
  expect(isWorthRetrying(FIRST_DRAFT, 402)).toBe(true);
});

describe("links", () => {
  it("bring back the same policy", () => {
    const policy = { ...FIRST_DRAFT, tries: 10, timeout: 2, wait: 0, jitter: true, key: true };
    expect(fromParams(new URLSearchParams(toParams(policy).toString()))).toEqual(policy);
    expect(toParams(FIRST_DRAFT).toString()).toBe("");
  });

  it("survive nonsense", () => {
    expect(fromParams(new URLSearchParams("tries=1e9&timeout=abc&wait=&jitter=maybe"))).toEqual({
      ...FIRST_DRAFT,
      wait: 0,
    });
  });
});
