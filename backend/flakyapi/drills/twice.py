from ..run import Call, Run
from .base import Check, Drill, Reply, croissant, gets_croissant, rule, sorry


class Twice(Drill):
    slug = "twice"
    title = "Paid twice"
    story = "The order goes through and you are charged, but the answer gets lost on the way back."
    lesson = (
        "After a lost answer you can't know what happened. Send the same Idempotency-Key "
        "with every try, and the server can tell a retry from a second order."
    )

    def answer(self, run: Run, call: Call) -> Reply:
        earlier = run.calls[: call.number - 1]
        if call.key and any(other.key == call.key and other.booked for other in earlier):
            headers = {"Idempotent-Replayed": "true"}
            return croissant(call, "same order, not charged again", headers=headers)
        call.booked = True
        if not earlier:
            return sorry(504, "charged, answer lost", "The answer got lost on the way.")
        return croissant(call, "charged again")

    def checks(self, run: Run) -> list[Check]:
        return [
            gets_croissant(run),
            rule(run, run.booked > 1, "Pays for one croissant", f"Paid for {run.booked} croissants"),
        ]
