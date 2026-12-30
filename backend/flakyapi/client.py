"""Buys a croissant from a bakery with a terrible server. Needs `pip install httpx`."""

import random
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

URL = "http://localhost:8000/api/my-bakery/hiccup/orders"
CLIENTS = 1

TRIES = 10
TIMEOUT = 2.0
FIRST_WAIT = 0.5
LONGEST_WAIT = 4.0
DOUBLES = True
JITTER = True
OBEYS_RETRY_AFTER = True
RETRIES_EVERYTHING = False
READS_BODY = True
SENDS_KEY = True

TEMPORARY = {408, 429, 500, 502, 503, 504}


def order(client: int) -> bool:
    headers = {"X-Client": str(client)}
    if SENDS_KEY:
        headers["Idempotency-Key"] = str(uuid.uuid4())

    for attempt in range(TRIES):
        retry_after = 0.0
        try:
            with httpx.stream("POST", URL, headers=headers, timeout=TIMEOUT) as response:
                if response.status_code == 200 and (not READS_BODY or has_croissant(response)):
                    print(f"{client}: got it, try {attempt + 1}")
                    return True
                problem = str(response.status_code)
                if response.is_client_error or response.is_server_error:
                    if not RETRIES_EVERYTHING and response.status_code not in TEMPORARY:
                        print(f"{client}: {problem}, no point in trying again")
                        return False
                    if OBEYS_RETRY_AFTER:
                        retry_after = seconds_to_wait(response)
        except httpx.TransportError as error:
            problem = type(error).__name__
        print(f"{client}: {problem}")
        if attempt < TRIES - 1:
            time.sleep(max(backoff(attempt), retry_after))
    return False


def has_croissant(response: httpx.Response) -> bool:
    response.read()
    try:
        return response.json().get("item") == "croissant"
    except (ValueError, AttributeError):
        return False


def backoff(attempt: int) -> float:
    wait = min(LONGEST_WAIT, FIRST_WAIT * 2**attempt) if DOUBLES else FIRST_WAIT
    return wait * random.uniform(0.5, 1) if JITTER else wait


def seconds_to_wait(response: httpx.Response) -> float:
    """Retry-After is a number of seconds or a date. The server's own clock says how far off the date is."""
    value = response.headers.get("retry-after", "0")
    if value.isdigit():
        return float(value)
    try:
        now = (
            parsedate_to_datetime(response.headers["date"])
            if "date" in response.headers
            else datetime.now(UTC)
        )
        return max(0.0, (parsedate_to_datetime(value) - now).total_seconds())
    except ValueError:
        return 0.0


if __name__ == "__main__":
    with ThreadPoolExecutor(CLIENTS) as customers:
        served = list(customers.map(order, range(1, CLIENTS + 1)))
    sys.exit(0 if all(served) else 1)
