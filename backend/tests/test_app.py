import pytest
from fastapi.testclient import TestClient

from flakyapi.app import app
from flakyapi.bakery import Town
from flakyapi.drills import DRILLS
from flakyapi.run import MAX_CALLS


@pytest.fixture
def client():
    # One event loop for the whole test, because runs are closed by a timer.
    with TestClient(app) as client:
        yield client


def test_lists_all_drills(client):
    assert [drill["slug"] for drill in client.get("/api/drills").json()] == list(DRILLS)


def test_order_and_verdict(client):
    base = "/api/test-order/hiccup"
    assert [client.post(f"{base}/orders").status_code for _ in range(3)] == [503, 503, 200]
    assert client.get(base).json()["state"] == "running"
    verdict = client.post(f"{base}/verdict").json()
    assert verdict["state"] == "failed"
    assert [check["ok"] for check in verdict["checks"]] == [True, False]


def test_a_call_after_the_verdict_starts_a_new_run(client):
    base = "/api/test-again/declined"
    client.post(f"{base}/orders")
    assert client.post(f"{base}/verdict").json()["state"] == "passed"
    client.post(f"{base}/orders")
    again = client.get(base).json()
    assert (again["state"], len(again["calls"])) == ("running", 1)


def test_start_over_forgets_the_calls(client):
    base = "/api/test-over/hiccup"
    client.post(f"{base}/orders")
    assert client.delete(base).status_code == 204
    assert client.get(base).json()["calls"] == []


def test_no_calls_is_not_a_success(client):
    assert client.post("/api/test-lazy/declined/verdict").json()["state"] == "failed"


@pytest.mark.parametrize("body", [b"", b"{not json", b"\xff\x00" * 1000])
def test_the_body_does_not_matter(client, body):
    assert client.post("/api/test-body/declined/orders", content=body).status_code == 402


def test_mistakes_in_the_address_are_explained(client):
    unknown = client.post("/api/test/lunch/orders")
    assert unknown.status_code == 404
    assert "hiccup" in unknown.json()["detail"]
    assert client.post("/api/No%20Such%20Name/hiccup/orders").status_code == 422
    wrong_method = client.get("/api/test/hiccup/orders")
    assert wrong_method.status_code == 404
    assert "POST" in wrong_method.json()["detail"]


def test_an_endless_loop_is_stopped(client):
    base = "/api/test-flood/declined"
    codes = [client.post(f"{base}/orders").status_code for _ in range(MAX_CALLS + 5)]
    assert codes[-1] == 429
    verdict = client.post(f"{base}/verdict").json()
    assert len(verdict["calls"]) == MAX_CALLS
    assert f"The bakery stopped counting after {MAX_CALLS} calls" in [c["text"] for c in verdict["checks"]]


def test_the_oldest_bakery_goes_first():
    town = Town(size=2)
    first = town.visit("first")
    second = town.visit("second")
    assert town.visit("first") is first
    town.visit("third")
    assert town.visit("first") is first
    assert town.visit("second") is not second
