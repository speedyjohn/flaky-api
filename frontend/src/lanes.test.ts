import { expect, it } from "vitest";
import type { Call, Snapshot } from "./api";
import { lanesOf, spanOf, ticksOf, waitsOf } from "./lanes";

const call = (number: number, arrived: number, left: number | null, client = "1"): Call => ({
  number,
  client,
  arrived,
  left,
  status: 503,
  note: "",
  hung_up: false,
  booked: false,
  served: false,
});

const snapshot = (state: Snapshot["state"], calls: Call[]): Snapshot => ({
  drill: "hiccup",
  state,
  clock: 0,
  receivedAt: 0,
  checks: [],
  zones: [],
  calls,
});

it("gives every try a lane, or every client in a crowd", () => {
  const calls = [call(1, 0, 0, "10"), call(2, 0, 0, "9"), call(3, 1, 1, "10")];
  expect(lanesOf(calls, 1).map(({ label }) => label)).toEqual(["1", "2", "3"]);
  expect(lanesOf(calls, 20).map(({ label, calls: own }) => [label, own.length])).toEqual([
    ["9", 1],
    ["10", 2],
  ]);
});

it("measures the pauses and skips overlapping calls", () => {
  expect(waitsOf([call(1, 0, 1), call(2, 1.5, null), call(3, 1.6, 2)])).toEqual([
    { lane: 1, from: 1, to: 1.5 },
  ]);
});

it("grows with the clock only while the run goes on", () => {
  const calls = [call(1, 0, 5)];
  expect(spanOf(snapshot("running", calls), 10)).toBeCloseTo(10.8);
  expect(spanOf(snapshot("passed", calls), 10)).toBeCloseTo(5.4);
  expect(spanOf(snapshot("running", [call(1, 0, null)]), 0.1)).toBe(2);
});

it("keeps the number of ticks readable", () => {
  expect(ticksOf(2, 10)).toEqual([0, 0.5, 1, 1.5, 2]);
  expect(ticksOf(300, 6)).toEqual([0, 60, 120, 180, 240, 300]);
});
