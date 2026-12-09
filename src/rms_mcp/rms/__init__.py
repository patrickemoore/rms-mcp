"""Read-only access to the RMS REST API."""

from rms_mcp.rms.client import RmsClient
from rms_mcp.rms.errors import RmsError, TooManyRecordsError

__all__ = ["RmsClient", "RmsError", "TooManyRecordsError"]
