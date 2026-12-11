"""One structured log line per sign-in and per tool call: who, what, with which arguments.

Results are never logged. Lines go to stdout as JSON, so Cloud Logging (or any host that keeps
container output) holds the trail. With one shared RMS credential this is the only record of
who looked at what.
"""

import json
import logging
import sys
import time
from typing import Any

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.context import CallNext, HandlerResult, ServerRequestContext

LOG = logging.getLogger("rms_mcp.audit")
MAX_ARGS = 2000


def install() -> None:
    """Send audit lines to stdout as bare JSON, whatever else configures logging."""
    if not LOG.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        LOG.addHandler(handler)
    LOG.setLevel(logging.INFO)
    LOG.propagate = False


def record(event: str, **fields: Any) -> None:  # noqa: ANN401 - any JSON-able value
    """Write one audit line."""
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    LOG.info(json.dumps({"audit": event, "time": stamp, **fields}, sort_keys=True, default=str))


async def audit_tool_calls(
    ctx: ServerRequestContext[Any, Any], call_next: CallNext
) -> HandlerResult:
    """Server middleware: log each ``tools/call`` with the caller's identity, then run it."""
    if ctx.method != "tools/call":
        return await call_next(ctx)
    params = dict(ctx.params or {})
    token = get_access_token()
    who = {"user": getattr(token, "email", None), "client": getattr(token, "client_id", None)}
    call = {"tool": params.get("name"), "arguments": _clip(params.get("arguments"))}
    outcome = "error"
    try:
        result = await call_next(ctx)
        outcome = "error" if _is_error(result) else "ok"
    finally:
        record("tool_call", outcome=outcome, **who, **call)
    return result


def _is_error(result: HandlerResult) -> bool:
    if isinstance(result, dict):
        return bool(result.get("isError"))
    return bool(getattr(result, "is_error", False))


def _clip(arguments: object) -> object:
    text = json.dumps(arguments, default=str)
    return arguments if len(text) <= MAX_ARGS else text[:MAX_ARGS] + "...(truncated)"
