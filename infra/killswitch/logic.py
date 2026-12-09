"""Decide whether to cut billing, and do it. Kept free of Google libraries so it is easy to test."""

from collections.abc import Callable, Mapping
from typing import Any

BILLING_API = "https://cloudbilling.googleapis.com/v1/projects/{project}/billingInfo"
Put = Callable[[str, dict[str, Any]], Any]


def over_budget(notification: Mapping[str, Any]) -> bool:
    """Return True once reported spend has reached the budget amount.

    ``notification`` is the JSON Cloud Billing publishes to the budget's Pub/Sub topic.
    """
    cost = float(notification.get("costAmount", 0))
    budget = float(notification.get("budgetAmount", 0))
    return budget > 0 and cost >= budget


def detach_billing(put: Put, project: str) -> str:
    """Unlink the billing account, which stops every paid service in the project."""
    url = BILLING_API.format(project=project)
    put(url, {"billingAccountName": ""})
    return url
