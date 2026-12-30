from ..run import Call, Run
from .base import Check, Drill, Reply, croissant, gets_croissant, rule, sorry

SHORTEST_PAUSE = 0.1


class Hiccup(Drill):
    slug = "hiccup"
    title = "Hiccup"
    story = "The oven goes out twice, then it works again."
    lesson = "A 503 means not now. Try a few more times, and leave a pause so the server can recover."

    def answer(self, run: Run, call: Call) -> Reply:
        if call.number <= 2:
            return sorry(503, "the oven went out", "The oven went out. We are lighting it again.")
        return croissant(call)

    def checks(self, run: Run) -> list[Check]:
        pauses = [
            after.arrived - before.left
            for before, after in zip(run.calls, run.calls[1:], strict=False)
            if before.left is not None
        ]
        return [
            gets_croissant(run),
            rule(
                run,
                any(pause < SHORTEST_PAUSE for pause in pauses),
                "Takes a breath between tries",
                "Tried again at once, without a pause",
            ),
        ]
