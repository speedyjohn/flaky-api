import "@fontsource-variable/gabarito";
import "@fontsource-variable/manrope";
import "./style.css";
import { loadDrills, loadPythonClient, orderUrl, watch, type Drill, type Snapshot } from "./api";
import { randomKey } from "./client";
import { byId, el, icon } from "./dom";
import { CHOICES, fromParams, SWITCHES, toParams, type Choice, type Policy } from "./policy";
import { fillIn } from "./python";
import { Runner } from "./runner";
import { Timeline } from "./timeline";

type Mode = "page" | "own";

const settings = byId<HTMLFormElement>("settings");
const offline = byId("offline");
const COPIED_MS = 1500;
const STATES = { waiting: "not tried", running: "running", passed: "survived", failed: "failed" };

/** Keeps the name over a reload, so the address in your own code stays valid. */
function nameBakery(): string {
  const fresh = `bakery-${randomKey().slice(0, 6)}`;
  try {
    const name = sessionStorage.getItem("bakery") ?? fresh;
    sessionStorage.setItem("bakery", name);
    return name;
  } catch {
    return fresh;
  }
}

function start(drills: Drill[], python: string): void {
  document.querySelector("main")!.hidden = false;
  const name = nameBakery();
  const bakeries: Record<Mode, string> = { page: `${name}-page`, own: name };
  const runner = new Runner(bakeries.page, drills);
  const timeline = new Timeline(byId("timeline"));
  const tabs = new Map(drills.map((drill) => [drill.slug, makeTab(drill)]));

  let mode: Mode = "page";
  let snapshots = new Map<string, Snapshot>();
  let line: EventSource | null = null;
  let policy: Policy;
  let drill: Drill;

  byId("drills").append(...tabs.values());

  function makeTab(target: Drill): HTMLButtonElement {
    const open = () => {
      look(target);
      render();
      remember();
    };
    return el("button", { type: "button", onclick: open }, el("span", {}, target.title));
  }

  function look(target: Drill): void {
    drill = target;
    tabs.get(drill.slug)!.scrollIntoView({ block: "nearest", inline: "center" });
  }

  function readUrl(): void {
    const params = new URLSearchParams(location.hash.slice(1));
    policy = fromParams(params);
    look(drills.find(({ slug }) => slug === params.get("day")) ?? drills[0]!);
    for (const choice of Object.keys(CHOICES) as Choice[]) {
      settings.querySelector<HTMLInputElement>(`[name=${choice}][value="${policy[choice]}"]`)!.checked = true;
    }
    for (const name of SWITCHES) {
      settings.querySelector<HTMLInputElement>(`[name=${name}]`)!.checked = policy[name];
    }
  }

  function remember(): void {
    const params = toParams(policy);
    params.set("day", drill.slug);
    history.replaceState(null, "", `#${params}`);
  }

  function listen(): void {
    line?.close();
    snapshots = new Map();
    line = watch(
      bakeries[mode],
      (snapshot) => {
        const isNew = snapshot.calls.length > 0 && snapshots.get(snapshot.drill)?.state !== "running";
        snapshots.set(snapshot.drill, snapshot);
        // Your own code decides what to look at, unless something is going on already.
        const isBusy = snapshots.get(drill.slug)?.state === "running";
        if (mode === "own" && snapshot.state === "running" && isNew && !isBusy) {
          look(drills.find(({ slug }) => slug === snapshot.drill)!);
          remember();
        }
        render();
      },
      (isUp) => {
        // A restarted server has forgotten everything.
        if (isUp && !offline.hidden && mode === "page") runner.start(policy);
        offline.hidden = isUp;
        offline.textContent = "The connection to the bakery is lost. Trying to get it back.";
      },
    );
  }

  function render(): void {
    const snapshot = snapshots.get(drill.slug) ?? null;
    for (const [slug, tab] of tabs) {
      const state = snapshots.get(slug)?.state ?? "waiting";
      tab.dataset.state = state;
      tab.ariaCurrent = String(slug === drill.slug);
      const mark = { waiting: "open", running: "open", passed: "croissant", failed: "no" }[state];
      tab.querySelector("svg")?.remove();
      tab.prepend(icon(mark, state === "passed" ? "croissant" : "icon"));
      tab.ariaLabel = `${tab.textContent}, ${STATES[state]}`;
    }
    byId("title").textContent = drill.title;
    byId("story").textContent = drill.story;
    renderRun(snapshot);
    renderScore();
    if (mode === "own") renderOwn();
  }

  function renderRun(snapshot: Snapshot | null): void {
    timeline.show(snapshot, drill.clients);
    const isEmpty = !snapshot?.calls.length;
    byId("timeline").dataset.empty = !isEmpty
      ? ""
      : mode === "own"
        ? "Waiting for the first call from your code"
        : "The client is on its way";
    const isOver = snapshot?.state === "passed" || snapshot?.state === "failed";
    byId("checks").replaceChildren(
      ...(snapshot?.checks ?? []).map(({ text, ok }) =>
        el(
          "li",
          { className: ok === null ? "open" : ok ? "yes" : "no" },
          icon(ok === null ? "open" : ok ? "yes" : "no"),
          text,
        ),
      ),
    );
    byId("lesson").textContent = isOver ? drill.lesson : "";
    const news = isOver ? `${drill.title}: ${STATES[snapshot.state]}.` : "";
    if (byId("news").textContent !== news) byId("news").textContent = news;
  }

  function renderScore(): void {
    const states = [...snapshots.values()].map(({ state }) => state);
    const survived = states.filter((state) => state === "passed").length;
    byId("survived").textContent = `${survived} of ${drills.length}`;
    byId("survived-note").textContent = states.includes("running")
      ? "bad days survived so far"
      : survived === drills.length
        ? "bad days survived. Ship it."
        : "bad days survived";
  }

  function renderOwn(): void {
    const url = orderUrl(bakeries.own, drill.slug);
    byId("url").textContent = url;
    byId("python").textContent = fillIn(python, policy, url, drill);
    byId("crowd-note").hidden = drill.clients === 1;
  }

  function readSettings(): void {
    const data = new FormData(settings);
    for (const choice of Object.keys(CHOICES) as Choice[]) policy[choice] = Number(data.get(choice));
    for (const name of SWITCHES) policy[name] = data.has(name);
  }

  settings.addEventListener("change", () => {
    readSettings();
    remember();
    runner.start(policy);
  });
  settings.addEventListener("submit", (event) => {
    event.preventDefault();
    runner.start(policy);
  });
  byId("mode").addEventListener("change", (event) => {
    mode = (event.target as HTMLInputElement).value as Mode;
    settings.hidden = mode === "own";
    byId("own").hidden = mode === "page";
    listen();
    render();
  });
  window.addEventListener("hashchange", () => {
    readUrl();
    render();
    runner.start(policy);
  });
  setUpCopy(byId<HTMLButtonElement>("copy-url"), "url");
  setUpCopy(byId<HTMLButtonElement>("copy-python"), "python");

  readUrl();
  listen();
  render();
  look(drill!);
  runner.start(policy!);
}

function setUpCopy(button: HTMLButtonElement, source: string): void {
  const label = button.textContent;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(byId(source).textContent ?? "");
      button.textContent = "Copied";
    } catch {
      getSelection()?.selectAllChildren(byId(source));
      button.textContent = "Selected, now copy it";
    }
    setTimeout(() => (button.textContent = label), COPIED_MS);
  });
}

try {
  const [drills, python] = await Promise.all([loadDrills(), loadPythonClient()]);
  start(drills, python);
} catch (error) {
  offline.hidden = false;
  offline.textContent = `The bakery does not answer. Start the server and reload the page. (${String(error)})`;
}
