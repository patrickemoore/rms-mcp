"""Assemble the remote (OAuth-protected, audited) server around any MCPServer factory."""

from typing import Any, Protocol

import httpx2
from mcp.server.auth.provider import OAuthAuthorizationServerProvider
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions
from mcp.server.mcpserver import MCPServer
from pydantic import AnyHttpUrl

from rms_mcp.remote import audit
from rms_mcp.remote.callback import make_callback
from rms_mcp.remote.oidc import OIDCClient
from rms_mcp.remote.provider import GateProvider
from rms_mcp.remote.sealing import Sealer
from rms_mcp.remote.settings import RemoteSettings


class ServerFactory(Protocol):
    """Builds the tool server with the auth pieces remote mode hands it."""

    def __call__(
        self,
        *,
        auth_server_provider: OAuthAuthorizationServerProvider[Any, Any, Any],
        auth: AuthSettings,
    ) -> MCPServer[Any]:
        """Return the server."""
        ...


def build_remote_server(
    settings: RemoteSettings,
    make_server: ServerFactory,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> MCPServer[Any]:
    """Wrap ``make_server``'s tools in the OIDC gate and audit log; ``transport`` is for tests."""
    provider = GateProvider(settings, Sealer(settings.seal_key), OIDCClient(settings, transport))
    auth = AuthSettings(
        issuer_url=AnyHttpUrl(settings.public_url),
        resource_server_url=AnyHttpUrl(f"{settings.public_url}/mcp"),
        client_registration_options=ClientRegistrationOptions(enabled=True),
        validate_token_resource=False,
    )
    server = make_server(auth_server_provider=provider, auth=auth)
    server.middleware.append(audit.audit_tool_calls)
    server.custom_route("/oauth/callback", methods=["GET"])(make_callback(provider))
    audit.install()
    return server
