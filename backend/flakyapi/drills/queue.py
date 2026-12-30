import math
import time
from email.utils import formatdate

from ..run import Call, Run
from .base import Check, Drill, Reply, Zone, croissant, gets_croissant, rule, sorry

PAUSE = 2.0
# Two clocks and a network are involved, so a hair too early is still on time.
TOLERANCE = 0.05


class Queue(Drill):
    slug = "queue"
    title = "Queue"
    story = "There is a queue, and the bakery tells you exactly when to come back."
    lesson = (
        "Retry-After comes with 429 and 503. It holds either seconds or a date, "
        "and here you get one of each. It counts more than your own schedule."
    )

    def answer(self, run: Run, call: Call) -> Reply:
        asked = [other.come_back_at for other in run.calls if other.come_back_at is not None]
        if len(asked) < 2 and (not asked or call.arrived >= asked[-1] - TOLERANCE):
            return self._send_away(call, as_date=bool(asked))
        if call.arrived < asked[-1] - TOLERANCE:
            seconds = math.ceil(asked[-1] - call.arrived)
            return self._too_many(f"too early, {seconds} s to go", str(seconds))
        return croissant(call)

    def _send_away(self, call: Call, as_date: bool) -> Reply:
        if not as_date:
            call.come_back_at = call.arrived + PAUSE
            return self._too_many(f"come back in {PAUSE:.0f} s", f"{PAUSE:.0f}")
        now = time.time()
        # HTTP dates have no fractions of a second.
        date = math.ceil(now + PAUSE)
        call.come_back_at = call.arrived + date - now
        return self._too_many("come back at a set time", formatdate(date, usegmt=True))

    def _too_many(self, note: str, retry_after: str) -> Reply:
        return sorry(429, note, "There is a queue.", headers={"Retry-After": retry_after})

    def zones(self, run: Run) -> list[Zone]:
        return [
            Zone(call.arrived, call.come_back_at, "asked to wait")
            for call in run.calls
            if call.come_back_at is not None
        ]

    def checks(self, run: Run) -> list[Check]:
        early = sum(
            zone.start < call.arrived < zone.end - TOLERANCE for zone in self.zones(run) for call in run.calls
        )
        times = "once" if early == 1 else f"{early} times"
        return [
            gets_croissant(run),
            rule(
                run, early > 0, "Comes back when it was asked to, not before", f"Came back too early {times}"
            ),
        ]
