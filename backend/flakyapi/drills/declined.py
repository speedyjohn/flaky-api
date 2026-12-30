from ..run import Call, Run
from .base import Check, Drill, Reply, rule, sorry


class Declined(Drill):
    slug = "declined"
    title = "Declined"
    story = "Your card is declined. It will be declined next time too."
    lesson = (
        "Most 4xx answers are about your request, so the same request fails the same way. "
        "Retry 408, 429 and 5xx, give up on the rest."
    )
    patience = 5.0

    def answer(self, run: Run, call: Call) -> Reply:
        return sorry(402, "card declined", "Your card was declined.")

    def checks(self, run: Run) -> list[Check]:
        count = len(run.calls)
        return [
            rule(run, count > 1, "Asks once and takes no for an answer", f"Tried the same card {count} times")
        ]
