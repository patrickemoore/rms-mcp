# Setup

rms-mcp runs on your computer, started by your MCP client over stdio. For claude.ai, ChatGPT or a
shared team server, see [remote.md](remote.md) instead.

## What you need from RMS

RMS has no personal API tokens or per-user sign-in on its API. Each organisation gets one REST API
credential, made of four values:

| Value | What it is |
| --- | --- |
| Client id and client password | your RMS customer account on the API |
| Agent id and agent password | the integration (the "agent") RMS has enabled for that account |

RMS issues these when REST API access is set up for your account. Ask for the `Datawarehouse`
module, which is RMS's read and reporting module; rms-mcp only reads, so it needs nothing more.
The agent can only see the properties RMS has activated for it; `list_properties` shows which.

## Claude Desktop extension (recommended)

Download `rms-mcp.mcpb` from the [latest release](https://github.com/patrickemoore/rms-mcp/releases/latest),
open it and click **Install**. Claude Desktop asks for the four credentials, your region and
whether to show guest names, and stores the passwords as sensitive settings. It runs the server
with its built-in `uv`, so there is nothing else to install.

## Claude Code

```sh
claude mcp add rms -e RMS_CLIENT_ID=1234 -e RMS_CLIENT_PASSWORD=... \
  -e RMS_AGENT_ID=5678 -e RMS_AGENT_PASSWORD=... -e RMS_REGION=au -- uvx rms-mcp
```

## Any MCP client with a JSON config

```json
{
  "mcpServers": {
    "rms": {
      "command": "uvx",
      "args": ["rms-mcp"],
      "env": {
        "RMS_CLIENT_ID": "1234",
        "RMS_CLIENT_PASSWORD": "paste-here",
        "RMS_AGENT_ID": "5678",
        "RMS_AGENT_PASSWORD": "paste-here",
        "RMS_REGION": "au"
      }
    }
  }
}
```

Claude Desktop's config file is under Settings → Developer → Edit Config; restart Claude Desktop
after saving. The file holds your passwords in plain text, which is why the extension is better.

## Settings

All settings are environment variables. Only the first four are required.

| Variable | Default | Meaning |
| --- | --- | --- |
| `RMS_CLIENT_ID` | required | RMS client id (a number) |
| `RMS_CLIENT_PASSWORD` | required | RMS client password |
| `RMS_AGENT_ID` | required | RMS agent id (a number) |
| `RMS_AGENT_PASSWORD` | required | RMS agent password |
| `RMS_REGION` | `au` | `au`, `us`, `eu` or `cn`. Picks the RMS host that tells the server where your account lives. |
| `RMS_BASE_URL` | discovered | Your account's API root, e.g. `https://restapi12.rmscloud.com`. Skips discovery. Must be HTTPS. |
| `RMS_MODULE_TYPE` | `datawarehouse` | RMS module to sign in with |
| `RMS_USE_TRAINING_DATABASE` | `false` | `true` reads RMS's training database instead of live data |
| `RMS_SHOW_GUEST_NAME` | `false` | `true` adds guest given and family names to reservations. Nothing else about guests is ever returned. |
| `RMS_MAX_RECORDS` | `5000` | Most records one query may page through. Past it, the tool asks the model to narrow the query. |
| `RMS_INSTRUCTIONS_FILE` | none | Path to a text file of notes added to the server's instructions (see below) |

On start-up the server checks the required values and exits with a message naming any that are
missing. It signs in to RMS on the first tool call, not before.

## Notes for your business

The repository holds no business-specific knowledge. If Claude should know, for example, which
property is your main one or what your payment-mode codes mean, write it in a short text file and
point `RMS_INSTRUCTIONS_FILE` at it:

```text
Property 1 is the main hotel; property 3 closed in 2025.
Payment mode "DB" means direct bill to a corporate account.
```

The file is read once at start-up and appended to the instructions every client sees. Don't put
guest data or secrets in it.

## Unreleased code from `main`

```sh
uvx --from https://github.com/patrickemoore/rms-mcp/archive/refs/heads/main.zip rms-mcp
```

`uvx --from git+https://...` doesn't work: the repository uses Git's SHA-256 object format, which
uv's Git fetch can't read yet.

## Local HTTP

`rms-mcp --http` serves streamable HTTP on `127.0.0.1:8000` (change with `--host` and `--port`)
for clients that can't start a process. It has no sign-in, so anyone who can reach the port reads
your RMS data; the server warns if you bind anywhere but localhost. Use `--remote` for anything
reachable from a network.

## Troubleshooting

| Message | Fix |
| --- | --- |
| `RMS_CLIENT_ID, ... not set` | Set the named variables in your client's config. |
| `RMS returned 401` | A wrong id or password, or the agent is not enabled for this client. |
| `RMS returned 403` | The agent may not use that endpoint, or RMS is blocking after too many requests. Wait a minute. |
| `RMS returned 429` | RMS's rate limit. Wait a minute and ask a narrower question. |
| `More than 5000 records match` | Narrow the dates or pick one property, or raise `RMS_MAX_RECORDS`. |
| `Could not reach RMS` | Check `RMS_REGION` or `RMS_BASE_URL`, and your network. |
