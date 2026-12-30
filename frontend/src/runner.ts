import { finish, orderUrl, startOver, type Drill } from "./api";
import { order } from "./client";
import type { Policy } from "./policy";

/** Sends the page's own client through all drills at once. A new start calls off the previous one. */
export class Runner {
  private controller = new AbortController();
  private running: Promise<unknown> = Promise.resolve();

  constructor(
    private readonly bakery: string,
    private readonly drills: Drill[],
  ) {}

  start(policy: Policy): void {
    this.controller.abort();
    const { signal } = (this.controller = new AbortController());
    // Calls of the old client must not end up in the new run.
    this.running = this.running.then(() =>
      Promise.allSettled(this.drills.map((drill) => this.run(drill, policy, signal))),
    );
  }

  private async run(drill: Drill, policy: Policy, signal: AbortSignal): Promise<void> {
    signal.throwIfAborted();
    await startOver(this.bakery, drill.slug, signal);
    const url = orderUrl(this.bakery, drill.slug);
    const clients = Array.from({ length: drill.clients }, (_, index) =>
      order(url, policy, index + 1, signal),
    );
    await Promise.all(clients);
    await finish(this.bakery, drill.slug, signal);
  }
}
