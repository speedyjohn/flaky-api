from ..run import Call, Run
from .base import Check, Drill, Reply, croissant, gets_croissant

PROXY_PAGE = "<!doctype html><title>Oops</title><h1>Something went wrong</h1>"


class Crumbs(Drill):
    slug = "crumbs"
    title = "Crumbs"
    story = "The bakery says 200 OK. The bag has half a croissant in it, and then an apology in HTML."
    lesson = (
        "The status arrives before the body does. Read all of it, "
        "and check that it is what you ordered, before you call it a success."
    )

    def answer(self, run: Run, call: Call) -> Reply:
        if call.number == 1:
            return Reply(200, "cut off halfway", {"order": 1, "item": "croissant"}, is_cut=True)
        if call.number == 2:
            return Reply(200, "an error page", PROXY_PAGE)
        return croissant(call)

    def checks(self, run: Run) -> list[Check]:
        return [gets_croissant(run)]
