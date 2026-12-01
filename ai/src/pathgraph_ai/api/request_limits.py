"""Bound HTTP request bodies before FastAPI decodes them."""
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class RequestLimits:
    def __init__(self, app: ASGIApp, maximum: int):
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return
        correlation_id = uuid4().hex
        scope.setdefault("state", {})["correlation_id"] = correlation_id
        pending: deque[Message] = deque()
        size = 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return  # Client disconnected while uploading.
            size += len(message.get("body", b""))
            if size > self.maximum:
                response = JSONResponse(
                    status_code=413,
                    content={
                        "code": "REQUEST_TOO_LARGE",
                        "message": "The request body exceeds the maximum size.",
                        "details": None,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "correlation_id": correlation_id,
                    },
                    headers={"X-Request-ID": correlation_id},
                )
                await response(scope, receive, send)
                return
            pending.append(message)
            if not message.get("more_body", False):
                break

        async def replay() -> Message:
            return pending.popleft() if pending else await receive()

        await self.app(scope, replay, send)
