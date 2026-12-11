"""Errors raised by the RMS client, worded so a model knows what to do next."""

import httpx2

HINTS = {
    400: "RMS rejected the request; check ids and dates",
    401: "the RMS credential or token was refused",
    403: (
        "the RMS agent may not use this endpoint, or the client is blocked after too many requests"
    ),
    404: "nothing exists at that id",
    429: "RMS rate limit reached; wait a minute and retry with fewer calls",
}


class RmsError(Exception):
    """A failed call to RMS, with a message safe to show a model."""

    def __init__(self, status: int, message: str) -> None:
        """Store the HTTP status alongside the readable message."""
        super().__init__(message)
        self.status = status


class TooManyRecordsError(RmsError):
    """A query matched more records than the server will page through."""

    def __init__(self, cap: int) -> None:
        """Tell the model how to narrow the query."""
        super().__init__(
            0, f"More than {cap} records match. Narrow the date window or pick one property."
        )


class ReadOnlyError(RmsError):
    """The client was asked to send something that could change data."""

    def __init__(self, method: str, path: str) -> None:
        """Refuse before anything leaves the server."""
        super().__init__(0, f"Refused {method} {path}: this server only reads from RMS")


def from_response(response: httpx2.Response) -> RmsError:
    """Turn a non-2xx response into a readable error, without echoing request data."""
    status = response.status_code
    hint = HINTS.get(status, "unexpected response from RMS")
    detail = _detail(response)
    return RmsError(status, f"RMS returned {status} ({hint}){': ' + detail if detail else ''}")


def _detail(response: httpx2.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text[:200]
    if isinstance(body, dict):
        return str(body.get("message") or body.get("Message") or body.get("error") or "")[:200]
    return str(body)[:200] if isinstance(body, str) else ""
