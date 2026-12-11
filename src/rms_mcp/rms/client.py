"""HTTP access to RMS. Only GET and POST to ``.../search`` are ever sent, so nothing can change."""

from collections.abc import Mapping
from typing import Any, Self

import httpx2

from rms_mcp.config import Settings
from rms_mcp.rms.errors import RmsError, from_response
from rms_mcp.rms.guard import AUTH_PATH, check_read_only, token_body
from rms_mcp.rms.token import TokenCache

Params = Mapping[str, str | int | None]
USER_AGENT = "rms-mcp (+https://github.com/patrickemoore/rms-mcp)"


class RmsClient:
    """Read-only RMS client bound to one organisation credential."""

    def __init__(
        self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        """Create the HTTP client; ``transport`` is for tests."""
        self.settings = settings
        self._base: str | None = settings.base_url
        self._http = httpx2.AsyncClient(
            headers={"User-Agent": USER_AGENT}, timeout=60.0, transport=transport
        )
        self._tokens = TokenCache(self._new_token)

    async def get(self, path: str, params: Params | None = None) -> Any:  # noqa: ANN401 - raw JSON
        """GET ``path`` relative to the API base and return decoded JSON."""
        return await self._call("GET", path, params, None)

    async def search(self, path: str, body: Mapping[str, Any], params: Params | None = None) -> Any:  # noqa: ANN401
        """POST a search body to a path ending in ``/search``."""
        return await self._call("POST", path, params, body)

    async def _call(
        self, method: str, path: str, params: Params | None, body: Mapping[str, Any] | None
    ) -> Any:  # noqa: ANN401
        check_read_only(method, path)
        query = {k: str(v) for k, v in (params or {}).items() if v is not None}
        for attempt in (1, 2):
            headers = {"authtoken": await self._tokens.get()}
            response = await self._send(method, await self._url(path), query, body, headers)
            if response.status_code == httpx2.codes.UNAUTHORIZED and attempt == 1:
                self._tokens.clear()  # expired early or revoked: one fresh token, then give up
                continue
            break
        if response.is_error:
            raise from_response(response)
        return response.json() if response.content else None

    async def _send(
        self, method: str, url: str, query: dict[str, str], body: object, headers: dict[str, str]
    ) -> httpx2.Response:
        try:
            return await self._http.request(method, url, params=query, json=body, headers=headers)
        except httpx2.HTTPError as exc:
            raise RmsError(0, f"Could not reach RMS: {type(exc).__name__}") from exc

    async def _url(self, path: str) -> str:
        if self._base is None:
            self._base = await self._discover()
        return f"{self._base}/{path.strip('/')}"

    async def _discover(self) -> str:
        """Ask RMS which regional host serves this client (``GET /clienturl/{id}``)."""
        s = self.settings
        response = await self._send("GET", f"{s.region_url}/clienturl/{s.client_id}", {}, None, {})
        if response.is_error:
            raise from_response(response)
        url = str(
            response.json()
            if response.headers.get("content-type", "").startswith("application/json")
            else response.text
        )
        return url.strip().strip('"').rstrip("/")

    async def _new_token(self) -> dict[str, Any]:
        body = token_body(self.settings)
        check_read_only("POST", AUTH_PATH)
        response = await self._send("POST", await self._url(AUTH_PATH), {}, body, {})
        if response.is_error:
            raise from_response(response)
        data: dict[str, Any] = response.json()
        return data

    async def aclose(self) -> None:
        """Close pooled connections."""
        await self._http.aclose()

    async def __aenter__(self) -> Self:
        """Use as an async context manager."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close on exit."""
        await self.aclose()
