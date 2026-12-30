import asyncio
import json
from collections.abc import Callable

from starlette.responses import Response
from starlette.types import Receive, Scope, Send

from .drills import Reply
from .run import Call, Run


class Delivery(Response):
    """Sends a reply the way the drill wants it: late, cut off, or to a client that is long gone."""

    def __init__(self, reply: Reply, run: Run, call: Call, on_change: Callable[[], None]) -> None:
        super().__init__()
        self.reply = reply
        self.run = run
        self.call = call
        self.on_change = on_change

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            if self.reply.after and await _hangs_up(receive, self.reply.after):
                self.call.hung_up = True
                return
            await self._send(send)
            self.call.served = self.reply.has_croissant and not self.call.hung_up
        finally:
            if self.call.left is None:
                self.call.left = self.run.clock
            self.on_change()

    async def _send(self, send: Send) -> None:
        reply = self.reply
        is_page = isinstance(reply.body, str)
        body = (reply.body if is_page else json.dumps(reply.body)).encode()
        headers = {
            "content-type": "text/html; charset=utf-8" if is_page else "application/json",
            "content-length": str(len(body)),
            "cache-control": "no-store",
            **reply.headers,
        }
        raw = [(name.lower().encode(), value.encode()) for name, value in headers.items()]
        await send({"type": "http.response.start", "status": reply.status, "headers": raw})
        if reply.is_cut:
            # The promised length never comes, so the server has to drop the connection.
            await send({"type": "http.response.body", "body": body[: len(body) // 2], "more_body": True})
        else:
            await send({"type": "http.response.body", "body": body})


async def _hangs_up(receive: Receive, seconds: float) -> bool:
    async def disconnect() -> None:
        while (await receive())["type"] != "http.disconnect":
            pass

    try:
        await asyncio.wait_for(disconnect(), seconds)
    except TimeoutError:
        return False
    return True
