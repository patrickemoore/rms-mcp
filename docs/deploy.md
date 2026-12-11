# Deploy remote mode to Google Cloud Run

`infra/` is an OpenTofu configuration that runs `rms-mcp --remote` on Cloud Run with a hard
spending cap. It is meant for one organisation, in a Google Cloud project used only for this.
Costs are in [cost.md](cost.md).

It passes `tofu validate`, tflint and plan-only `tofu test` runs with mocked providers, but has
**not yet been applied to a real Google Cloud project**. It pulls the image the release publishes
to GHCR, by digest: Artifact Registry's remote repository caches a tag forever, so a re-pushed tag
would never reach Cloud Run.

## What it creates

| Resource | Why |
| --- | --- |
| Cloud Run service `rms-mcp`, 0–1 instances, 512 MiB | the MCP server, public so Claude and ChatGPT can reach it; the app signs users in itself |
| Artifact Registry remote repo for `ghcr.io` | Cloud Run can't pull from GHCR directly; keeps 2 versions |
| Secret Manager: RMS client and agent passwords, OIDC client secret, sealing key | credentials outside env files and outside OpenTofu state |
| Service account `rms-mcp-run` | reads only those secrets |
| Budget → Pub/Sub → `billing-killswitch` function | hard stop at `budget_amount` |

## Steps (about 15 minutes the first time)

Shortcut for steps 1 and 4: in [Cloud Shell](https://shell.cloud.google.com), run
`git clone https://github.com/patrickemoore/rms-mcp && rms-mcp/scripts/gcp-bootstrap.sh`.
If it stops, run `cd ~/rms-mcp && git pull && scripts/gcp-bootstrap.sh PROJECT_ID` to resume with
the project it created. It creates
a new project, links your billing account, keeps OpenTofu state in a private bucket in that
project, and applies `infra/` with only the secrets, registry and kill switch. Then continue at
step 5. Settings such as RMS ids and the OIDC client are only needed from step 6.

1. Create a Google Cloud project with billing linked, install OpenTofu and `gcloud`, and run
   `gcloud auth application-default login`.
2. Create an OIDC application at your identity provider (Google, Microsoft Entra, Amazon Cognito,
   Okta and others work). Leave the redirect URI for step 6.
3. `cd infra && cp terraform.tfvars.example terraform.tfvars` and fill it in. Keep
   `deploy_service = false` for now.
4. `tofu init && tofu apply`. This creates the empty secrets, the kill switch and the registry.
5. `../scripts/put-secrets.sh YOUR_PROJECT_ID`. It asks for the RMS client password, RMS agent
   password and OIDC client secret without echoing them, and generates the sealing key.
6. Set `image` to the release's digest (`patrickemoore/rms-mcp@sha256:...`, shown on the GHCR
   package page) and `deploy_service = true`, run `tofu apply` again, register the `oidc_redirect_uri` output on
   your OIDC application, and add the `mcp_url` output as a custom connector in Claude or ChatGPT.

To change a credential later, run `scripts/put-secrets.sh YOUR_PROJECT_ID rms-agent-password`
(or another secret id) and redeploy with `gcloud run services update rms-mcp --region REGION`.
Replacing `rms-mcp-seal-key` signs every user out.

## Configuration contract

The service gets these environment variables. Values in **bold** come from Secret Manager.

| Variable | From |
| --- | --- |
| `PUBLIC_URL` | the service's deterministic `run.app` URL |
| `RMS_CLIENT_ID`, `RMS_AGENT_ID` | `rms_client_id`, `rms_agent_id` |
| **`RMS_CLIENT_PASSWORD`**, **`RMS_AGENT_PASSWORD`** | secrets `rms-client-password`, `rms-agent-password` |
| `RMS_MODULE_TYPE` | `rms_module_type` (default `datawarehouse`) |
| `RMS_BASE_URL` | `rms_base_url`, only when set; otherwise the server discovers it |
| `RMS_REGION` | `rms_region` (`au`, `us`, `eu` or `cn`), only when set; picks the host used to discover the API root |
| `RMS_SHOW_GUEST_NAME` | `show_guest_name`, `true` or `false` |
| `RMS_INSTRUCTIONS_FILE` | `/etc/rms-mcp/instructions.md`, only when `operator_instructions` is set |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID` | `oidc_issuer`, `oidc_client_id` |
| **`OIDC_CLIENT_SECRET`**, **`SEAL_KEY`** | secrets `rms-mcp-oidc-client-secret`, `rms-mcp-seal-key` |
| `ALLOWED_EMAILS`, `ALLOWED_DOMAINS` | comma-separated `allowed_emails`, `allowed_domains` |
| `OIDC_REQUIRE_VERIFIED_EMAIL` | `oidc_require_verified_email`, default `true`; `false` only for providers such as Entra that omit `email_verified` |
| `SESSION_DAYS` | `session_days`, 1 to 90, default 7 |

`extra_env` passes any other optional setting the server reads, such as
`RMS_USE_TRAINING_DATABASE` (`true` to query the RMS training database) or `RMS_MAX_RECORDS`
(default 5000, the most records one query may return before the server asks the model to narrow
it). It is stored in OpenTofu state, so never put a secret in it.

Operator instructions are not secret, but Cloud Run mounts files only from Secret Manager, so
they live in a fifth secret, `rms-mcp-instructions`, written by OpenTofu.

## State

No credential is in the OpenTofu state: secrets are created empty and filled by
`put-secrets.sh`. The state does hold your RMS ids, allowlist and operator instructions, so keep
`terraform.tfstate` private (it is git-ignored) or use a remote backend.

## Audit log

The server writes a JSON line with an `audit` key for each sign-in and tool call (user, tool,
arguments, never results) to stdout, which Cloud Logging keeps for 30 days by default. Read it with
`gcloud logging read 'resource.labels.service_name="rms-mcp" AND jsonPayload.audit:*' --project YOUR_PROJECT_ID`.

## If RMS blocks Cloud Run

RMS may refuse requests from Google Cloud IP ranges. If live checks fail with connection or 403
errors that work from your own machine, run the container on a small VM with a fixed IP (or in
your own AWS account) using the same environment variables, and ask RMS to allow that IP.

## Organisations with domain-restricted sharing

If the project sits in a Google Workspace organisation that enforces
`iam.allowedPolicyMemberDomains`, two grants are refused: `allUsers` as Cloud Run invoker (the
public endpoint) and Google's budget service account on the Pub/Sub topic (the spending cap).
Override the policy on this project only, then apply again:

```sh
printf 'name: projects/PROJECT_ID/policies/iam.allowedPolicyMemberDomains\nspec:\n  rules:\n  - allowAll: true\n' > policy.yaml
gcloud org-policies set-policy policy.yaml
```

`gcloud org-policies delete iam.allowedPolicyMemberDomains --project PROJECT_ID` puts the
organisation's policy back.
