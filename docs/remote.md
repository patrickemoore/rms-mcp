# Remote mode (Claude and ChatGPT connectors)

`rms-mcp --remote` serves streamable HTTP at `/mcp` and protects it with OAuth 2.1. Claude or
ChatGPT registers itself (dynamic client registration), uses PKCE, and sends each person to
**your own sign-in provider** (Google Workspace, Microsoft Entra ID, Amazon Cognito, Okta, Auth0,
Keycloak or any other OpenID Connect provider). Only addresses on your allowlist get in.

RMS has no per-user accounts on the API. Every allowed person sees everything the server's one
RMS credential can see, so the allowlist and the audit log are the whole access story.

## How sign-in works

1. The AI app registers with `POST /register` and opens `/authorize`.
2. rms-mcp sends the person to your provider, with its own PKCE challenge and a nonce.
3. The provider redirects back to `/oauth/callback`. rms-mcp swaps the code for an ID token and
   checks issuer, audience, expiry, nonce and a verified email. If the email is not allowed, the
   person is sent back to the app with `access_denied`.
4. The app swaps rms-mcp's short-lived code (with its PKCE verifier) at `POST /token` for an
   access token (1 hour) and a refresh token.

A session lasts `SESSION_DAYS` (default 7) from sign-in, however often it is refreshed. After
that the person signs in at your provider again, so disabling them there takes effect within
that time. The allowlist is checked again on every request, so removing an address takes effect
as soon as the server restarts with the new list.

Nothing is stored. Client ids, codes and tokens are AES-256-GCM sealed blobs, each bound to its
purpose, so the server scales to zero and needs no database.

## Setup

1. At your provider, create an OIDC web application (confidential client) with redirect URI
   `https://YOUR-HOST/oauth/callback` and the `openid email` scopes. Note the issuer URL, client
   id and client secret.
2. Make a sealing key: `python -c "import base64,os; print(base64.b64encode(os.urandom(32)).decode())"`
3. Run the server with these environment variables (plus the `RMS_*` credential variables, which remote mode reads the same way as stdio):

   | Variable | Value |
   | --- | --- |
   | `PUBLIC_URL` | `https://YOUR-HOST` (HTTPS, no trailing slash) |
   | `OIDC_ISSUER` | the provider's issuer, e.g. `https://accounts.google.com` |
   | `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET` | from step 1 |
   | `SEAL_KEY` | from step 2 |
   | `ALLOWED_EMAILS` | comma-separated addresses, e.g. `ann@example.com,bob@example.com` |
   | `ALLOWED_DOMAINS` | optional, comma-separated domains; at least one of the two lists is required |
   | `OIDC_SCOPES` | optional, default `openid email` |
   | `OIDC_REQUIRE_VERIFIED_EMAIL` | optional, default `true` (see below) |
   | `SESSION_DAYS` | optional, 1 to 90, default 7 |

   ```sh
   uvx rms-mcp --remote --host 0.0.0.0 --port 8080
   ```

4. Add `https://YOUR-HOST/mcp` as a custom connector in Claude (Settings, Connectors) or ChatGPT.

### Provider notes

| Provider | `OIDC_ISSUER` | Notes |
| --- | --- | --- |
| Google | `https://accounts.google.com` | Don't put `gmail.com` in `ALLOWED_DOMAINS`. |
| Microsoft Entra ID | `https://login.microsoftonline.com/TENANT-ID/v2.0` | Use your tenant id, not `common`. Entra's `email` claim is not verified by default; prefer `ALLOWED_EMAILS`, and only set `OIDC_REQUIRE_VERIFIED_EMAIL=false` for a single-tenant app whose users can't edit their own email. |
| Amazon Cognito | `https://cognito-idp.REGION.amazonaws.com/POOL-ID` | Turn off self sign-up, or rely on `ALLOWED_EMAILS`. |

## Audit log

Each sign-in and each tool call writes one JSON line to stdout:

```json
{"audit": "tool_call", "time": "2026-12-09T13:00:00Z", "user": "ann@example.com", "client": "...", "tool": "search_reservations", "arguments": {"dates": "arrive", "from_date": "2026-12-01", "to_date": "2026-12-07"}, "outcome": "ok"}
{"audit": "sign_in", "time": "2026-12-09T12:59:58Z", "user": "eve@elsewhere.test", "outcome": "denied"}
```

Results are never logged. Arguments longer than 2000 characters are truncated. On Cloud Run,
filter Logs Explorer on `jsonPayload.audit="tool_call"`.

## Limits and trade-offs

- **The ID token's signature is not checked.** It comes straight from the provider's HTTPS
  token endpoint, which OpenID Connect Core 1.0 section 3.1.3.7 allows in place of a signature
  check. All other claim checks are made. The provider's endpoints must be HTTPS (plain HTTP is accepted only on 127.0.0.1 or localhost, for local testing).
- **No early revocation.** Sealed tokens expire rather than being revoked. Remove the address and
  restart to cut one person off; change `SEAL_KEY` to end every session.
- **Codes are not single-use.** rms-mcp's authorization code lasts 2 minutes and is useless
  without the AI app's PKCE verifier.
