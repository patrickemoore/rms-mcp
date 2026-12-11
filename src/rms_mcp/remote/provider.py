"""OAuth authorization server for MCP clients that hands sign-in to the operator's OIDC provider.

Clients register dynamically and use PKCE (the MCP SDK checks both). Nothing is stored: client
ids, codes and tokens are sealed blobs (see ``sealing.py``). The allowlist is checked again every
time a token is used, so removing an address takes effect as soon as the server restarts.
"""

import base64
import hashlib
import secrets

from mcp.server.auth.provider import AuthorizationParams, OAuthAuthorizationServerProvider
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from rms_mcp.remote import tokens
from rms_mcp.remote.oidc import OIDCClient
from rms_mcp.remote.sealing import Sealer
from rms_mcp.remote.settings import RemoteSettings

STATE_TTL = 600


class GateProvider(
    OAuthAuthorizationServerProvider[tokens.UserCode, tokens.UserRefresh, tokens.UserAccessToken]
):
    """Implements the SDK's ``OAuthAuthorizationServerProvider`` protocol."""

    def __init__(self, settings: RemoteSettings, sealer: Sealer, oidc: OIDCClient) -> None:
        """Seal every blob with ``sealer`` and sign users in through ``oidc``."""
        self.settings, self.sealer, self.oidc = settings, sealer, oidc

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        """Replace the generated id with one that carries the registration itself."""
        body = client_info.model_dump(mode="json", exclude={"client_id"}, exclude_none=True)
        client_info.client_id = self.sealer.seal("client", body)

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        """Rebuild a registered client from its id."""
        body = self.sealer.open("client", client_id)
        return OAuthClientInformationFull(client_id=client_id, **body) if body else None

    async def authorize(
        self, client: OAuthClientInformationFull, params: AuthorizationParams
    ) -> str:
        """Send the user to the OIDC provider, carrying the client's request in the sealed state."""
        nonce, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(48)
        pending = params.model_dump(mode="json") | {"client_id": client.client_id}
        state = self.sealer.seal(
            "state", pending | {"nonce": nonce, "verifier": verifier}, STATE_TTL
        )
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        return await self.oidc.authorize_url(state=state, nonce=nonce, challenge=challenge)

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, code: str
    ) -> tokens.UserCode | None:
        """Open a code minted by the callback."""
        found = tokens.read_code(self.sealer, code)
        return found if found and found.client_id == client.client_id else None

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: tokens.UserCode
    ) -> OAuthToken:
        """Issue this server's tokens for the signed-in user."""
        del client
        return tokens.issue(self.sealer, authorization_code, authorization_code.scopes)

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, token: str
    ) -> tokens.UserRefresh | None:
        """Open a refresh token for this client, if its user is still allowed."""
        found = tokens.read_refresh(self.sealer, token)
        ok = found and found.client_id == client.client_id and self.settings.allows(found.email)
        return found if ok else None

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: tokens.UserRefresh,
        scopes: list[str],
    ) -> OAuthToken:
        """Rotate tokens within the same session."""
        del client
        return tokens.issue(self.sealer, refresh_token, scopes or refresh_token.scopes)

    async def load_access_token(self, token: str) -> tokens.UserAccessToken | None:
        """Open an access token presented to /mcp, if its user is still allowed."""
        found = tokens.read_access(self.sealer, token)
        return found if found and self.settings.allows(found.email) else None

    async def revoke_token(self, token: object) -> None:
        """Sealed tokens can't be revoked singly; they expire. A new SEAL_KEY ends all sessions."""
