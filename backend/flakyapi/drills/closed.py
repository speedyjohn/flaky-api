from ..run import Call, Run
from .base import Check, Drill, Reply, Zone, croissant, gets_croissant, goal, rule, sorry

LUNCH = 7.0
KNOCKS = 6
LATE = 5.0


class Closed(Drill):
    slug = "closed"
    title = "Closed"
    story = f"Lunch break for {LUNCH:.0f} seconds. There is no sign on the door that says how long."
    lesson = (
        "Wait longer after every failure, up to a limit. "
        "A short outage costs you little, and a long one is not made worse by your knocking."
    )

    def answer(self, run: Run, call: Call) -> Reply:
        if call.arrived < LUNCH:
            return sorry(503, "closed", "Closed.")
        return croissant(call)

    def zones(self, run: Run) -> list[Zone]:
        return [Zone(0.0, LUNCH, "closed")] if run.calls else []

    def checks(self, run: Run) -> list[Check]:
        knocks = sum(call.arrived < LUNCH for call in run.calls)
        came = next((call.arrived for call in run.calls if call.arrived >= LUNCH), None)
        return [
            gets_croissant(run),
            rule(
                run,
                knocks > KNOCKS,
                f"Knocks no more than {KNOCKS} times on a closed door",
                f"Knocked {knocks} times on a closed door, {KNOCKS} are fine",
            ),
            goal(
                run,
                came is not None and came <= LUNCH + LATE,
                f"Is back within {LATE:.0f} seconds after lunch",
                "Never came back after lunch" if came is None else f"Came {came - LUNCH:.0f} s after lunch",
            ),
        ]
