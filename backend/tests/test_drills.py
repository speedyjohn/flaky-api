"""Every drill against made up calls, without waiting for real seconds to pass."""

import pytest

from flakyapi.drills import DRILLS
from flakyapi.run import Call, Run


def play(slug: str, *calls: tuple[float, float], key: str | None = None, clients: int = 1) -> Run:
    """Sends calls that arrive and end at the given times, then closes the run."""
    run = Run()
    for index, (arrived, left) in enumerate(calls):
        call = Call(index + 1, str(index % clients + 1), key, arrived)
        run.calls.append(call)
        reply = DRILLS[slug].answer(run, call)
        call.status, call.left = reply.status, left
        call.hung_up = left - arrived < reply.after
        call.served = reply.has_croissant and not call.hung_up
    run.is_over = True
    return run


def complaints(slug: str, run: Run) -> list[str]:
    return [check.text for check in DRILLS[slug].checks(run) if not check.ok]


def at(*times: float) -> list[tuple[float, float]]:
    return [(time, time) for time in times]


@pytest.mark.parametrize(
    ("slug", "calls"),
    [
        ("hiccup", at(0, 0.5, 1)),
        ("silence", [(0, 2), (2.5, 3.4)]),
        ("declined", at(0)),
        ("queue", at(0, 2, 5.1)),
        ("closed", at(0, 0.5, 1.5, 3.5, 7.5)),
        ("crumbs", at(0, 0.5, 1)),
    ],
)
def test_a_sensible_client_survives(slug, calls):
    assert complaints(slug, play(slug, *calls)) == []


@pytest.mark.parametrize(
    ("slug", "calls", "complaint"),
    [
        ("hiccup", at(0), "Left without a croissant"),
        ("hiccup", at(0, 0.01, 0.02), "Tried again at once, without a pause"),
        ("silence", [(0, 12), (12.5, 13.4)], "Listened to silence for 12 seconds"),
        ("silence", [(0, 0.5), (1, 1.5)], "Hung up on an honest answer that takes 0.8 s"),
        ("declined", at(0, 1, 2), "Tried the same card 3 times"),
        ("queue", at(0, 1, 2.1, 5.2), "Came back too early once"),
        ("closed", at(*range(8)), "Knocked 7 times on a closed door, 6 are fine"),
        ("closed", at(0, 3, 15), "Came 8 s after lunch"),
        ("closed", at(0, 3), "Never came back after lunch"),
        ("crumbs", at(0), "Left without a croissant"),
        ("twice", at(0, 1), "Paid for 2 croissants"),
    ],
)
def test_a_careless_client_hears_why_it_failed(slug, calls, complaint):
    assert complaint in complaints(slug, play(slug, *calls))


def test_the_same_key_is_charged_once():
    assert complaints("twice", play("twice", *at(0, 1, 2), key="abc")) == []


def test_calling_again_means_the_first_call_was_given_up():
    run = Run()
    first = run.arrive("1", None)
    other = run.arrive("2", None)
    run.arrive("1", None)
    assert first.hung_up and first.left is not None
    assert not other.hung_up and other.left is None


def test_queue_gives_seconds_first_and_a_date_second():
    run = Run()
    values = []
    for number, arrived in enumerate((0.0, 2.0), start=1):
        call = Call(number, "1", None, arrived)
        run.calls.append(call)
        values.append(DRILLS["queue"].answer(run, call).headers["Retry-After"])
    assert values[0] == "2"
    assert values[1].endswith("GMT")
    assert 2 <= run.calls[1].come_back_at - 2.0 < 3


def test_rush_serves_one_at_a_time():
    together = play("rush", *at(*[0.001 * index for index in range(20)]), clients=20)
    assert complaints("rush", together) == ["Only 1 of 20 customers got a croissant"]
    spread_out = play("rush", *at(*[0.11 * index for index in range(20)]), clients=20)
    assert complaints("rush", spread_out) == []


@pytest.mark.parametrize("slug", DRILLS)
def test_nothing_is_judged_before_the_first_call(slug):
    assert all(check.ok is None for check in DRILLS[slug].checks(Run()))
