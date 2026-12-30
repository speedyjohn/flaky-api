# Flaky API

A bakery with a terrible server. Every order goes wrong in a different way, and your client has to come home with a croissant anyway.

![Twenty clients retry in step and fail together, then a bit of randomness spreads them out](docs/demo.gif)

There are eight bad days. One client has to survive all of them.

| Day | What goes wrong | What helps |
|---|---|---|
| Hiccup | `503` twice, then it works | a few tries with a pause |
| No answer | the server picks up and says nothing | a timeout, but not too short |
| Declined | `402`, now and forever | giving up |
| Queue | `429` with seconds, then `429` with a date | `Retry-After` |
| Closed | down for 7 seconds | waiting longer every time |
| Crumbs | `200 OK` with half a body, then with an HTML page | checking the whole answer |
| Paid twice | the order goes through, the answer doesn't | `Idempotency-Key` |
| Rush hour | 20 clients at once, one baker | randomness in the wait |

The page comes with a client you can set up with a few switches. It really calls the API, and every change sends it through all eight days again. The settings are in the link.

## Your own code

Open the **Your code** tab and send a `POST` to the address there. It works from any language, and the body can be empty. The timeline shows your calls as they come in, with what you did right and wrong. The same tab has a Python client with your settings to start from.

You don't need the page for that. Pick any name for your bakery and use it in a test:

```bash
BAKERY=http://localhost:8000/api/my-bakery

curl -X DELETE $BAKERY/queue         # start over
python my_client.py $BAKERY/queue/orders
curl -X POST $BAKERY/queue/verdict   # {"state": "passed", "checks": [...], ...}
```

The days are called `hiccup`, `silence`, `declined`, `queue`, `closed`, `crumbs`, `twice` and `rush`. For `rush`, send 20 clients at once with different `X-Client` headers.

## Running it

You need Python 3.12+ and Node 20+.

```bash
cd frontend
npm install
npm run build

cd ../backend
pip install -e .
uvicorn flakyapi.app:app --timeout-graceful-shutdown 1
```

Open http://localhost:8000. For frontend work, run `npm run dev` alongside.

Tests: `pip install -e .[dev] && pytest` in `backend`, `npm test` in `frontend`.

## How it works

Each day is one small file in [drills](backend/flakyapi/drills). It has two jobs: decide what to answer to a call, and look at all calls so far and say which rules were broken. To add a day, write another file and put it on the list.

The failures are real. A silent server holds the connection and notices when you hang up. A cut answer promises 33 bytes, sends 16 and drops the connection. All of it depends on the calls you made and not on chance, so the same client gets the same trouble every time.

A run begins with the first call and ends when the client has been quiet for long enough: one second after a croissant, 5 or 10 without one. The page's own client says when it is done, so it doesn't have to wait.

There are two clients that follow the same settings, [one for the browser](frontend/src/client.ts) and [one in Python](backend/flakyapi/client.py). The tests send the Python one through all eight days on a real server, once with good settings and once with bad ones.

## Limits

- everything is kept in memory, so it has to be a single process, and a restart forgets all runs
- 300 calls per run, then the bakery stops counting
- anybody who knows the name of your bakery can order there
- a proxy in between may hide that a client hung up. Then the bakery only notices when the client calls again, so the bar is a bit too long
- good settings for a croissant are not good settings for everything. A timeout of 2 seconds fits here because honest answers take less than one

The fonts are Gabarito and Manrope (OFL).
