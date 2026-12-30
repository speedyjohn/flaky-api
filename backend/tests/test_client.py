"""The Python client from the page against a real server, because timeouts and broken connections need one."""

import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
import uvicorn

from flakyapi import client as example
from flakyapi.app import app
from flakyapi.drills import DRILLS

SOURCE = Path(example.__file__).read_text()
CARELESS = {
    "TRIES = 10": "TRIES = 5",
    "TIMEOUT = 2.0": "TIMEOUT = 7.0",
    "DOUBLES = True": "DOUBLES = False",
    "JITTER = True": "JITTER = False",
    "OBEYS_RETRY_AFTER = True": "OBEYS_RETRY_AFTER = False",
    "RETRIES_EVERYTHING = False": "RETRIES_EVERYTHING = True",
    "READS_BODY = True": "READS_BODY = False",
    "SENDS_KEY = True": "SENDS_KEY = False",
}


@pytest.fixture(scope="module")
def server():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        running = uvicorn.Server(uvicorn.Config(app, log_level="critical", timeout_graceful_shutdown=1))
        thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]})
        thread.start()
        while not running.started:
            time.sleep(0.01)
        yield f"http://127.0.0.1:{port}"
        running.should_exit = True
        thread.join()


def survivors(server: str, bakery: str, changes: dict[str, str], folder: Path) -> set[str]:
    """Runs client.py through all drills at once, each in its own process."""

    def run(slug: str) -> bool:
        base = f"{server}/api/{bakery}/{slug}"
        settings = {
            f'URL = "{example.URL}"': f'URL = "{base}/orders"',
            "CLIENTS = 1\n": f"CLIENTS = {DRILLS[slug].clients}\n",
            **changes,
        }
        source = SOURCE
        for old, new in settings.items():
            assert old in source
            source = source.replace(old, new)
        script = folder / f"client_{slug}.py"
        script.write_text(source)
        subprocess.run([sys.executable, script], check=False, stdout=subprocess.DEVNULL)
        return httpx.post(f"{base}/verdict").json()["state"] == "passed"

    with ThreadPoolExecutor(len(DRILLS)) as pool:
        return {slug for slug, ok in zip(DRILLS, pool.map(run, DRILLS), strict=True) if ok}


def test_the_careful_client_survives_everything(server, tmp_path):
    assert survivors(server, "careful", {}, tmp_path) == set(DRILLS)


def test_the_careless_client_survives_only_the_hiccup(server, tmp_path):
    assert survivors(server, "careless", CARELESS, tmp_path) == {"hiccup"}


def test_a_cut_answer_is_really_cut(server):
    with pytest.raises(httpx.RemoteProtocolError):
        httpx.post(f"{server}/api/cut/crumbs/orders")


def test_silence_closes_the_run(server, monkeypatch):
    monkeypatch.setattr(type(DRILLS["declined"]), "patience", 0.2)
    base = f"{server}/api/quiet/declined"
    httpx.post(f"{base}/orders")
    time.sleep(0.4)
    assert httpx.get(base).json()["state"] == "passed"


def test_watchers_see_a_call_come_in(server):
    with httpx.stream("GET", f"{server}/api/watched/events") as events:
        lines = (line for line in events.iter_lines() if line)
        for _ in DRILLS:
            assert '"state": "waiting"' in next(lines)
        httpx.post(f"{server}/api/watched/declined/orders")
        assert '"state": "running"' in next(lines)
