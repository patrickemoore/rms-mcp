"""An HTTP client wired straight to the fake, plus a logged-in variant."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from starlette.applications import Starlette

from tests.fake_rms import AGENT_ID, AGENT_PASSWORD, CLIENT_ID, CLIENT_PASSWORD, create_app

LOGIN: dict[str, Any] = {
    "agentId": AGENT_ID,
    "agentPassword": AGENT_PASSWORD,
    "clientId": CLIENT_ID,
    "clientPassword": CLIENT_PASSWORD,
    "moduleType": ["datawarehouse"],
}


@asynccontextmanager
async def fake_http(
    app: Starlette | None = None, *, login: bool = True
) -> AsyncIterator[httpx2.AsyncClient]:
    """A client for the fake; with ``login`` it already carries a valid ``authtoken`` header."""
    transport = httpx2.ASGITransport(app=app or create_app())
    async with httpx2.AsyncClient(transport=transport, base_url="https://restapi.test") as http:
        if login:
            token = (await http.post("/authToken", json=LOGIN)).json()["token"]
            http.headers["authtoken"] = token
        yield http
