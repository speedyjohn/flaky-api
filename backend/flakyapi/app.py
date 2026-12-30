import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi import Path as UrlPart
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

from .bakery import Bakery, Town
from .delivery import Delivery
from .drills import DRILLS, Drill

FRONTEND = Path(__file__).parents[2] / "frontend" / "dist"
CLIENT = Path(__file__).with_name("client.py")
MAX_LABEL = 100

app = FastAPI(title="Flaky API", docs_url=None, redoc_url=None, openapi_url=None)
town = Town()


def find_bakery(bakery: Annotated[str, UrlPart(pattern=r"^[a-z0-9-]{1,40}$")]) -> Bakery:
    return town.visit(bakery)


def find_drill(drill: str) -> Drill:
    if drill not in DRILLS:
        raise HTTPException(404, f"There is no drill called {drill[:40]!r}. Try one of: {', '.join(DRILLS)}.")
    return DRILLS[drill]


AnyBakery = Annotated[Bakery, Depends(find_bakery)]
AnyDrill = Annotated[Drill, Depends(find_drill)]
Label = Annotated[str | None, Header(max_length=MAX_LABEL)]


@app.get("/api/drills")
def list_drills() -> list[dict[str, object]]:
    return [
        {
            "slug": drill.slug,
            "title": drill.title,
            "story": drill.story,
            "lesson": drill.lesson,
            "clients": drill.clients,
        }
        for drill in DRILLS.values()
    ]


@app.get("/api/client.py")
def get_client() -> FileResponse:
    return FileResponse(CLIENT, media_type="text/x-python")


@app.get("/api/{bakery}/events")
async def watch(bakery: AnyBakery) -> StreamingResponse:
    async def stream() -> AsyncIterator[str]:
        async for snapshot in bakery.watch():
            yield f"data: {json.dumps(snapshot)}\n\n" if snapshot else ": still here\n\n"

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@app.post("/api/{bakery}/{drill}/orders")
async def order(
    bakery: AnyBakery, drill: AnyDrill, idempotency_key: Label = None, x_client: Label = None
) -> Delivery:
    """The flaky part. Whatever is in the body, you get a croissant."""
    run = bakery.open_run(drill)
    call = run.arrive(x_client or "1", idempotency_key)
    if call is None:
        bakery.changed(drill)
        raise HTTPException(429, "That is far too many calls. The bakery stopped counting.")
    reply = drill.answer(run, call)
    call.status, call.note = reply.status, reply.note
    bakery.changed(drill)
    return Delivery(reply, run, call, lambda: bakery.changed(drill))


@app.get("/api/{bakery}/{drill}")
async def peek(bakery: AnyBakery, drill: AnyDrill) -> JSONResponse:
    return JSONResponse(bakery.snapshot(drill), headers={"Cache-Control": "no-store"})


@app.delete("/api/{bakery}/{drill}", status_code=204)
async def start_over(bakery: AnyBakery, drill: AnyDrill) -> None:
    bakery.forget(drill)


@app.post("/api/{bakery}/{drill}/verdict")
async def finish(bakery: AnyBakery, drill: AnyDrill) -> dict[str, object]:
    return bakery.finish(drill)


@app.get("/api/{path:path}")
def nothing_here(path: str) -> None:
    raise HTTPException(404, "There is nothing here. Orders are made with POST /api/{bakery}/{drill}/orders.")


if FRONTEND.is_dir():
    # Locally the server hosts the frontend itself, on Vercel the CDN does it.
    @app.get("/{path:path}", include_in_schema=False)
    async def frontend(path: str) -> FileResponse:
        file = (FRONTEND / path).resolve()
        is_asset = file.is_relative_to(FRONTEND.resolve()) and file.is_file()
        return FileResponse(file if is_asset else FRONTEND / "index.html")
