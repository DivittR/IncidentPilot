import hmac
import os

from starlette.datastructures import Headers
from starlette.responses import JSONResponse


PUBLIC_PATHS = {
    "/health",
    "/auth/status",
    "/docs",
    "/openapi.json",
    "/redoc",
}


class DemoAccessMiddleware:
    """Shared-code gate for hosted demo endpoints.

    Local development stays open when DEMO_ACCESS_KEY is unset.
    On Render, protected routes fail closed until the key is configured.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        if scope["method"] == "OPTIONS" or path in PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return

        expected_key = os.getenv("DEMO_ACCESS_KEY", "").strip()
        is_render = os.getenv("RENDER", "").lower() == "true"

        if not expected_key:
            if not is_render:
                await self.app(scope, receive, send)
                return

            response = JSONResponse(
                status_code=503,
                content={"detail": "Demo access is not configured on the server."},
            )
            await response(scope, receive, send)
            return

        authorization = Headers(scope=scope).get("authorization", "")
        scheme, separator, supplied_key = authorization.partition(" ")

        if (
            not separator
            or scheme.lower() != "bearer"
            or not hmac.compare_digest(supplied_key.strip(), expected_key)
        ):
            response = JSONResponse(
                status_code=401,
                content={"detail": "A valid IncidentPilot demo access code is required."},
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
