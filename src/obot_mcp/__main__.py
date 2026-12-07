import asyncio
import hmac
import logging
import os

import httpx
import uvicorn
from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp, Receive, Scope, Send

from .catalog import Catalog
from .server import build


class RequireToken:
    def __init__(self, app: ASGIApp, token: str) -> None:
        self._app = app
        self._expected = f"Bearer {token}".encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            given = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(given, self._expected):
                await send({"type": "http.response.start", "status": 401, "headers": []})
                await send({"type": "http.response.body", "body": b""})
                return
        await self._app(scope, receive, send)


async def serve() -> None:
    token = os.environ["OBOT_MCP_TOKEN"]
    host, port = os.environ.get("OBOT_MCP_LISTEN", "0.0.0.0:8000").rsplit(":", 1)

    async with httpx.AsyncClient(
        base_url=os.environ.get("OBOT_URL", "http://obot:8080"),
        headers={"Authorization": f"Bearer {os.environ['OBOT_API_KEY']}"},
        timeout=30,
    ) as client:
        app = build(Catalog(client)).streamable_http_app(
            stateless_http=True,
            json_response=True,
            # Obot connects through a published port, so the Host varies; the token guards access.
            transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        )
        server = uvicorn.Server(uvicorn.Config(RequireToken(app, token), host=host, port=int(port)))
        await server.serve()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(serve())


if __name__ == "__main__":
    main()
