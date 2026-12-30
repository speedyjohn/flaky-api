import source from "../../backend/flakyapi/client.py?raw";
import { expect, it } from "vitest";
import type { Drill } from "./api";
import { FIRST_DRAFT } from "./policy";
import { fillIn } from "./python";

const drill: Drill = { slug: "rush", title: "", story: "", lesson: "", clients: 20 };

it("puts every setting into the constants of the real client", () => {
  const python = fillIn(source, { ...FIRST_DRAFT, wait: 1, key: true }, "http://x/orders", drill);
  for (const line of [
    'URL = "http://x/orders"',
    "CLIENTS = 20",
    "TRIES = 5",
    "TIMEOUT = None",
    "FIRST_WAIT = 1.0",
    "LONGEST_WAIT = 4.0",
    "DOUBLES = False",
    "JITTER = False",
    "OBEYS_RETRY_AFTER = False",
    "RETRIES_EVERYTHING = True",
    "READS_BODY = False",
    "SENDS_KEY = True",
  ]) {
    expect(python.split("\n")).toContain(line);
  }
  expect(python.split("\n")).toHaveLength(source.split("\n").length);
});
