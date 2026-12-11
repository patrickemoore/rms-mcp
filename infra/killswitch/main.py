"""Pub/Sub-triggered entry point. Deployed by infra/killswitch.tf."""

import base64
import json
import os
from typing import Any

import functions_framework
import google.auth
import logic  # type: ignore[import-not-found]  # flat import inside the function bundle
from google.auth.transport.requests import AuthorizedSession


@functions_framework.cloud_event
def stop_billing(event: Any) -> None:  # noqa: ANN401 - CloudEvent
    """Detach billing when a budget notification reports spend at or over the limit."""
    notification = json.loads(base64.b64decode(event.data["message"]["data"]))
    if not logic.over_budget(notification):
        return
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-billing"])
    session = AuthorizedSession(credentials)
    url = logic.detach_billing(
        lambda u, body: session.put(u, json=body).raise_for_status(), os.environ["PROJECT_ID"]
    )
    print(f"Budget exceeded; detached billing via {url}")  # noqa: T201 - goes to Cloud Logging
