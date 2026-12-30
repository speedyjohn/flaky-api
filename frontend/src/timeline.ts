import type { Call, Snapshot } from "./api";
import { svg } from "./dom";
import { lanesOf, spanOf, ticksOf, waitsOf, type Lane } from "./lanes";

const AXIS = 28;
const TOP = 30;
const EDGE = 16;
const TALLEST_LANE = 46;
const NARROW_LANE = 48;
const NARROW = 560;
/** Below this height a lane has no room for words. */
const READABLE = 15;
const SLOW_FRAME = 250;

const seconds = (value: number) => `${Number(value.toFixed(value < 1 ? 2 : 1))} s`;

/** Draws every call of a run as a bar, in the order they came. */
export class Timeline {
  private snapshot: Snapshot | null = null;
  private clients = 1;
  private frame = 0;
  private pause = 0;
  private readonly calm = matchMedia("(prefers-reduced-motion: reduce)");

  constructor(private readonly host: HTMLElement) {
    new ResizeObserver(() => this.draw()).observe(host);
  }

  show(snapshot: Snapshot | null, clients: number): void {
    this.snapshot = snapshot;
    this.clients = clients;
    cancelAnimationFrame(this.frame);
    clearTimeout(this.pause);
    this.tick();
  }

  private readonly tick = () => {
    this.draw();
    if (this.snapshot?.state !== "running") return;
    if (this.calm.matches) this.pause = window.setTimeout(this.tick, SLOW_FRAME);
    else this.frame = requestAnimationFrame(this.tick);
  };

  private draw(): void {
    const { clientWidth: width, clientHeight: height } = this.host;
    if (!width) return;
    const picture = svg("svg", { width, height, "aria-hidden": "true" });
    const { snapshot } = this;
    if (snapshot?.calls.length) {
      const isRunning = snapshot.state === "running";
      const clock = snapshot.clock + (isRunning ? (performance.now() - snapshot.receivedAt) / 1000 : 0);
      picture.append(...this.paint(snapshot, clock, width, height));
    }
    this.host.replaceChildren(picture);
  }

  private paint(snapshot: Snapshot, clock: number, width: number, height: number): SVGElement[] {
    const lanes = lanesOf(snapshot.calls, this.clients);
    const isCrowd = this.clients > 1;
    const isNarrow = width < NARROW;
    const start = isCrowd ? 48 : isNarrow ? EDGE : 270;
    const span = spanOf(snapshot, clock);
    const x = (time: number) => start + (time / span) * (width - start - EDGE - 28);

    const bottom = height - AXIS;
    const tallest = isNarrow && !isCrowd ? NARROW_LANE : TALLEST_LANE;
    const lane = Math.min(tallest, (bottom - TOP) / lanes.length);
    const isStacked = isNarrow && !isCrowd && lane > 28;
    const bar = Math.min(16, lane * 0.6);
    const middle = (index: number) => TOP + lane * index + (isStacked ? lane - bar : lane / 2);

    const drawing: SVGElement[] = [];
    for (const tick of ticksOf(span, isNarrow ? 6 : 10)) {
      drawing.push(
        svg("line", { class: "tick", x1: x(tick), x2: x(tick), y1: TOP - 8, y2: bottom }),
        svg("text", { class: "axis", x: x(tick), y: height - 9, "text-anchor": "middle" }, `${tick} s`),
      );
    }
    for (const zone of snapshot.zones) {
      const from = x(zone.start);
      const size = Math.min(x(zone.end), width) - from;
      drawing.push(
        svg("rect", { class: "zone", x: from, y: TOP - 8, width: size, height: bottom - TOP + 8 }),
      );
      if (size > 80) drawing.push(svg("text", { class: "axis", x: from + 4, y: TOP - 14 }, zone.label));
    }

    if (!isCrowd) {
      for (const wait of waitsOf(snapshot.calls)) {
        const [from, to, y] = [x(wait.from), x(wait.to), middle(wait.lane)];
        drawing.push(svg("line", { class: "wait", x1: from, x2: to, y1: y, y2: y }));
        if (to - from > 48 && lane > READABLE && !isStacked) {
          const label = seconds(wait.to - wait.from);
          drawing.push(
            svg("text", { class: "pause", x: (from + to) / 2, y: y + 4, "text-anchor": "middle" }, label),
          );
        }
      }
    }

    lanes.forEach((row, index) => {
      const y = middle(index);
      if (lane > READABLE - 3 && isCrowd) {
        drawing.push(svg("text", { class: "axis", x: 32, y: y + 4, "text-anchor": "end" }, row.label));
      } else if (lane > READABLE && !isCrowd) {
        drawing.push(this.describe(row, isStacked ? y - bar - 3 : y + 5));
      }
      for (const call of row.calls) {
        const from = x(call.arrived);
        const size = Math.max(isCrowd ? bar : bar * 0.75, x(call.left ?? clock) - from);
        const shape = { x: from, y: y - bar / 2, width: size, height: bar, rx: bar / 2.6 };
        drawing.push(svg("rect", { class: `call ${kindOf(call)}`, ...shape }));
        if (call.booked || call.served) {
          const wide = Math.min(40, lane * 1.15);
          const place = { x: from + size + 4, y: y - wide * 0.46, width: wide, height: wide * 0.875 };
          const className = call.served ? "croissant" : "croissant lost";
          drawing.push(svg("use", { href: "#croissant", class: className, ...place }));
        }
      }
    });
    return drawing;
  }

  private describe({ calls }: Lane, y: number): SVGElement {
    const call = calls[0]!;
    const status = call.hung_up ? "Hung up" : call.left === null ? "Waiting" : String(call.status);
    const note = call.left === null || call.hung_up ? "" : call.note;
    return svg("text", { x: EDGE, y }, svg("tspan", { class: "status" }, status), ` ${note}`);
  }
}

function kindOf(call: Call): string {
  if (call.left === null) return "pending";
  if (call.hung_up) return "silent";
  return call.served ? "served" : "failed";
}
