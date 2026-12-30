import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { order } from "./client";
import { FIRST_DRAFT } from "./policy";

const fetchMock = vi.fn<typeof fetch>();
const CROISSANT = JSON.stringify({ item: "croissant" });
const quick = { ...FIRST_DRAFT, tries: 3, wait: 0 };
const never = new AbortController().signal;

beforeEach(() => vi.stubGlobal("fetch", fetchMock));
afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
});

const answer = (...answers: (Response | Error)[]) => {
  for (const next of answers) {
    if (next instanceof Error) fetchMock.mockRejectedValueOnce(next);
    else fetchMock.mockResolvedValueOnce(next);
  }
};

it("tries again after errors and broken connections", async () => {
  answer(new Response("", { status: 503 }), new TypeError("Failed to fetch"), new Response(CROISSANT));
  expect(await order("/", quick, 1, never)).toBe(true);
  expect(fetchMock).toHaveBeenCalledTimes(3);
});

it("stops after the last try", async () => {
  answer(...Array.from({ length: 3 }, () => new Response("", { status: 503 })));
  expect(await order("/", quick, 1, never)).toBe(false);
});

it("believes a 200 unless it checks the answer", async () => {
  answer(new Response("<h1>Oops</h1>"));
  expect(await order("/", quick, 1, never)).toBe(true);
  answer(new Response("<h1>Oops</h1>"), new Response("null"), new Response(CROISSANT));
  expect(await order("/", { ...quick, readsBody: true }, 1, never)).toBe(true);
  expect(fetchMock).toHaveBeenCalledTimes(4);
});

it("keeps the same key for every try", async () => {
  answer(new Response("", { status: 504 }), new Response(CROISSANT));
  await order("/", { ...quick, key: true }, 1, never);
  const keys = fetchMock.mock.calls.map(([, init]) => new Headers(init?.headers).get("idempotency-key"));
  expect(keys[0]).toMatch(/^[0-9a-f]{16}$/);
  expect(keys[1]).toBe(keys[0]);
});

it("stops in the middle of a wait when it is called off", async () => {
  answer(new Response("", { status: 503 }));
  const controller = new AbortController();
  const result = order("/", { ...quick, wait: 60 }, 1, controller.signal);
  setTimeout(() => controller.abort(), 10);
  await expect(result).rejects.toThrow();
  expect(fetchMock).toHaveBeenCalledTimes(1);
});
