from collections import deque
from threading import Lock
from time import monotonic

from starlette.responses import JSONResponse


class InvestigationRateLimitMiddleware:
    def __init__(
        self,
        app,
        investigation_limit=5,
        runbook_search_limit=10,
        window_seconds=60
    ):
        self.app = app
        self.window_seconds = window_seconds
        self.limits = {
            "investigation": investigation_limit,
            "runbook_search": runbook_search_limit
        }
        self.requests = {}
        self.lock = Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return

        parts = scope["path"].strip("/").split("/")

        if (
            len(parts) == 3
            and parts[0] == "incidents"
            and parts[2] == "investigate"
        ):
            route = "investigation"
        elif parts == ["runbooks", "search"]:
            route = "runbook_search"
        else:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        client_ip = client[0] if client else "unknown"
        bucket = f"{client_ip}:{route}"
        now = monotonic()

        with self.lock:
            history = self.requests.setdefault(bucket, deque())

            while history and now - history[0] >= self.window_seconds:
                history.popleft()

            blocked = len(history) >= self.limits[route]

            if blocked:
                retry_after = max(
                    1,
                    int(self.window_seconds - (now - history[0]) + 0.999)
                )
            else:
                history.append(now)
                retry_after = 0

            # Remove inactive client buckets periodically.
            if len(self.requests) > 5000:
                expired = [
                    key for key, timestamps in self.requests.items()
                    if not timestamps
                    or now - timestamps[-1] >= self.window_seconds
                ]
                for key in expired:
                    self.requests.pop(key, None)

        if blocked:
            response = JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please try again later."
                },
                headers={"Retry-After": str(retry_after)}
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
