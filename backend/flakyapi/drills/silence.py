from ..run import Call, Run
from .base import Check, Drill, Reply, croissant, gets_croissant, rule, sorry

SILENCE = 12.0
HONEST_WORK = 0.8
LONGEST_WAIT = 5.0


class Silence(Drill):
    slug = "silence"
    title = "No answer"
    story = "The first call is picked up, and then nobody says a word. Honest answers take almost a second."
    lesson = (
        "Most HTTP libraries wait for minutes or forever by default. "
        "Set a timeout a bit above the slowest honest answer."
    )

    def answer(self, run: Run, call: Call) -> Reply:
        if call.number == 1:
            return sorry(504, "nobody spoke", "Sorry, were you still there?", after=SILENCE)
        return croissant(call, "a slow croissant", after=HONEST_WORK)

    def checks(self, run: Run) -> list[Check]:
        waited = 0.0
        if run.calls:
            first = run.calls[0]
            waited = (first.left if first.left is not None else run.clock) - first.arrived
        impatient = any(call.hung_up for call in run.calls[1:])
        return [
            gets_croissant(run),
            rule(
                run,
                waited > LONGEST_WAIT,
                f"Hangs up on silence within {LONGEST_WAIT:.0f} seconds",
                f"Listened to silence for {waited:.0f} seconds",
            ),
            rule(
                run,
                impatient,
                "Lets an honest answer finish",
                f"Hung up on an honest answer that takes {HONEST_WORK} s",
            ),
        ]
