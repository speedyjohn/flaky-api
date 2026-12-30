"""One visitor's bakery: the current run of every drill, and everybody who is watching."""

import asyncio
from collections import OrderedDict
from collections.abc import AsyncIterator
from dataclasses import asdict

from .drills import DRILLS, Check, Drill
from .run import MAX_CALLS, Run

# After a success, a short look at whether the client keeps calling anyway.
SETTLE = 1.0
BATCH = 0.05
HEARTBEAT = 15.0
MAX_BAKERIES = 1000


class Bakery:
    def __init__(self) -> None:
        self.runs: dict[str, Run] = {}
        self._watchers: set[asyncio.Queue[str]] = set()
        self._closing: dict[str, asyncio.TimerHandle] = {}

    @property
    def is_watched(self) -> bool:
        return bool(self._watchers)

    def open_run(self, drill: Drill) -> Run:
        """The run a new call belongs to. A finished one makes way for the next."""
        run = self.runs.get(drill.slug)
        if run is None or run.is_over:
            run = self.runs[drill.slug] = Run()
        return run

    def forget(self, drill: Drill) -> None:
        self.runs[drill.slug] = Run()
        self.changed(drill)

    def finish(self, drill: Drill) -> dict[str, object]:
        self.open_run(drill).is_over = True
        self.changed(drill)
        return self.snapshot(drill)

    def changed(self, drill: Drill) -> None:
        """Tells the watchers, and works out when silence will mean that the run is over."""
        if timer := self._closing.pop(drill.slug, None):
            timer.cancel()
        run = self.runs[drill.slug]
        quiet_since = run.quiet_since()
        if quiet_since is not None and not run.is_over:
            is_served = len(run.served_clients) >= drill.clients
            closes_at = quiet_since + (SETTLE if is_served else drill.patience)
            loop = asyncio.get_running_loop()
            self._closing[drill.slug] = loop.call_later(closes_at - run.clock, self.finish, drill)
        for watcher in self._watchers:
            watcher.put_nowait(drill.slug)

    def snapshot(self, drill: Drill) -> dict[str, object]:
        run = self.runs.get(drill.slug) or Run()
        checks = drill.checks(run)
        if run.is_flooded:
            checks.append(Check(f"The bakery stopped counting after {MAX_CALLS} calls", False))
        if run.is_over:
            state = "passed" if run.calls and all(check.ok for check in checks) else "failed"
        else:
            state = "running" if run.calls else "waiting"
        return {
            "drill": drill.slug,
            "state": state,
            "clock": run.clock if run.calls else 0.0,
            "checks": [asdict(check) for check in checks],
            "zones": [asdict(zone) for zone in drill.zones(run)],
            "calls": [asdict(call) for call in run.calls],
        }

    async def watch(self) -> AsyncIterator[dict[str, object] | None]:
        """Yields what changed, or None now and then to show that the line is alive."""
        queue: asyncio.Queue[str] = asyncio.Queue()
        self._watchers.add(queue)
        try:
            for drill in DRILLS.values():
                yield self.snapshot(drill)
            while True:
                try:
                    slugs = {await asyncio.wait_for(queue.get(), HEARTBEAT)}
                except TimeoutError:
                    yield None
                    continue
                # A rush makes a hundred changes a second, nobody can see them one by one.
                await asyncio.sleep(BATCH)
                while not queue.empty():
                    slugs.add(queue.get_nowait())
                for slug in slugs:
                    yield self.snapshot(DRILLS[slug])
        finally:
            self._watchers.discard(queue)


class Town:
    """All bakeries by name. The one nobody has visited for the longest time goes first."""

    def __init__(self, size: int = MAX_BAKERIES) -> None:
        self._size = size
        self._bakeries: OrderedDict[str, Bakery] = OrderedDict()

    def visit(self, name: str) -> Bakery:
        bakery = self._bakeries.setdefault(name, Bakery())
        self._bakeries.move_to_end(name)
        if len(self._bakeries) > self._size:
            idle = (key for key, other in self._bakeries.items() if not other.is_watched and key != name)
            if (oldest := next(idle, None)) is not None:
                del self._bakeries[oldest]
        return bakery
