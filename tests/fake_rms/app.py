"""Starlette app that answers like an RMS regional REST host (e.g. restapi12) for the paths we use."""

from datetime import timedelta

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from tests.fake_rms import auth, routes
from tests.fake_rms.auth import FakeState

GET_LOOKUPS = frozenset({"properties", "areas", "categories", "paymentModes", "marketSegments", "bookingSources"})


def _is_read(method: str, path: str) -> bool:
    """The only calls a read-only client may make: GET, or POST to a path ending in /search."""
    return method == "GET" or (method == "POST" and path.endswith("/search"))


async def endpoint(request: Request) -> Response:
    """Guard, authenticate, then route one data call."""
    state: FakeState = request.app.state.fake
    path = request.path_params["path"].strip("/")
    state.requests.append(f"{request.method} /{path}")
    if not _is_read(request.method, path):
        state.writes.append(f"{request.method} /{path}")
        return routes.error("The requested resource does not support this method.", 405)
    if state.fail_next:
        return routes.error("Simulated failure", state.fail_next.pop(0))
    if not state.valid(request.headers.get("authtoken")):
        return routes.error("Authorization has been denied for this request.", 401)
    return await _route(request, path)


async def _route(request: Request, path: str) -> Response:
    if path == "reservations/search" and request.method == "POST":
        return await routes.reservation_search(request)
    if request.method != "GET":
        return routes.error("Not found", 404)
    if path in GET_LOOKUPS:
        return routes.lookup(request, path)
    kind, _, rest = path.partition("/")
    if kind == "reservations" and rest:
        raw_id, _, part = rest.partition("/")
        return routes.reservation(request, raw_id, part)
    return routes.error("Not found", 404)


def create_app(token_lifetime: timedelta = timedelta(hours=24)) -> Starlette:
    """Build the fake. Inspect or steer it through ``app.state.fake`` (a :class:`FakeState`)."""
    app = Starlette(
        routes=[
            Route("/authToken", auth.auth_token, methods=["POST"]),
            Route("/_fake/state", auth.state_view, methods=["GET"]),
            Route("/clientUrl/{client_id}", auth.client_url, methods=["GET"]),
            Route("/clienturl/{client_id}", auth.client_url, methods=["GET"]),
            Route("/{path:path}", endpoint, methods=["GET", "POST", "PUT", "PATCH", "DELETE"]),
        ]
    )
    app.state.fake = FakeState(token_lifetime=token_lifetime)
    return app
