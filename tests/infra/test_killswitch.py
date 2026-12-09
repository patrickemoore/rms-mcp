"""Billing kill-switch decision and action."""

from typing import Any

import pytest

from infra.killswitch import logic


@pytest.mark.parametrize(
    ("notification", "expected"),
    [
        ({"costAmount": 1.0, "budgetAmount": 1.0}, True),
        ({"costAmount": 3.2, "budgetAmount": 1.0}, True),
        ({"costAmount": 0.49, "budgetAmount": 1.0}, False),
        ({"costAmount": 5, "budgetAmount": 0}, False),
        ({}, False),
    ],
)
def test_over_budget(notification: dict[str, Any], expected: bool) -> None:  # noqa: FBT001
    assert logic.over_budget(notification) is expected


def test_detach_billing_clears_the_account() -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    url = logic.detach_billing(lambda u, body: calls.append((u, body)), "demo-project")
    assert url == "https://cloudbilling.googleapis.com/v1/projects/demo-project/billingInfo"
    assert calls == [(url, {"billingAccountName": ""})]
