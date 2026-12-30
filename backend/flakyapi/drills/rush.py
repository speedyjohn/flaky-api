from ..run import Call, Run
from .base import Check, Drill, Reply, croissant, goal, rule, sorry

CUSTOMERS = 20
SERVING = 0.1
FAIR_SHARE = 5


class Rush(Drill):
    slug = "rush"
    title = "Rush hour"
    story = (
        f"{CUSTOMERS} customers walk in at once. There is one baker, "
        "and she sends away whoever comes while she is busy."
    )
    lesson = (
        "Clients that fail together retry together and fail together again. "
        "A random part in every wait spreads them out."
    )
    clients = CUSTOMERS

    def answer(self, run: Run, call: Call) -> Reply:
        last_served = max((other.arrived for other in run.calls if other.status == 200), default=None)
        if last_served is not None and call.arrived < last_served + SERVING:
            return sorry(503, "too busy", "One at a time, please.")
        return croissant(call)

    def checks(self, run: Run) -> list[Check]:
        served = len(run.served_clients)
        limit = CUSTOMERS * FAIR_SHARE
        return [
            goal(
                run,
                served >= CUSTOMERS,
                f"All {CUSTOMERS} customers get a croissant",
                f"Only {served} of {CUSTOMERS} customers got a croissant",
            ),
            rule(
                run,
                len(run.calls) > limit,
                f"Needs no more than {limit} calls for that",
                f"Needed {len(run.calls)} calls, {limit} are plenty",
            ),
        ]
