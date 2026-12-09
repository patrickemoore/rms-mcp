# What it costs to run

The reference deployment in `infra/` aims at **USD 0 a month** and is capped by a kill switch at
`budget_amount` (default 1, in your billing account's currency). Every free tier below is counted
**per billing account**, across all its projects, so other projects on the same account share it.

## Expected monthly bill

Assumes one organisation, a few people, about 2,000 tool calls a month, region `us-central1`.

| Component | Expected use | Free tier it relies on | Expected cost |
| --- | --- | --- | --- |
| Cloud Run, 0–1 instance, 1 vCPU, 512 MiB, request-based billing | ~2,000 requests, ~3,000 vCPU-s, ~1,500 GiB-s | 2M requests, 180,000 vCPU-s, 360,000 GiB-s | 0 |
| Cloud Run outbound data | a few MB of compact JSON to Claude or ChatGPT | 1 GiB from North America | 0 |
| Secret Manager | 4 active versions (5 with operator instructions); ~5 reads per cold start | 6 active versions, 10,000 accesses | 0 |
| Artifact Registry remote repo for `ghcr.io` | 2 cached image versions, ~150 MB each at most | 0.5 GB storage | 0 |
| Kill switch: budget, Pub/Sub topic, Cloud Run function | a few budget messages a day | 2M function invocations, 10 GiB Pub/Sub | 0 |
| Cloud Storage bucket for the function's source | one zip of a few KB | 5 GB-months in `us-central1`, `us-east1`, `us-west1` | 0 |
| Cloud Build (builds the function on `tofu apply`) | ~2 build-minutes per change | 2,500 build-minutes | 0 |
| Cloud Logging (one audit line per tool call) | well under 10 MB | 50 GiB per project, default 30-day retention | 0 |
| **Total** | | | **USD 0** |

RMS responses coming in to Cloud Run are inbound traffic, which Google does not charge for.

## Where it could cost money

- **Shared billing account.** A second server on the same account (for example tanda-mcp, which
  keeps 2 secret versions) can push Secret Manager past 6 active versions. Each extra version is
  about USD 0.06 a month. Disable old versions with `gcloud secrets versions disable`.
- **Regions outside the US.** Cloud Run's free tier is measured at `us-central1` prices, so a
  more expensive region uses it up faster, and the function-source bucket is only free in the
  three US regions above (outside them it costs well under a cent). The RMS API is reachable from
  any region; US regions add some latency per RMS call but keep the bill at zero.
- **Heavy use.** Free Cloud Run compute covers roughly 50 hours of busy CPU a month. Large
  reservation searches are the expensive calls; the server pages and trims them.
- **Abuse.** The endpoint is public so Claude and ChatGPT can reach it, but every MCP request
  needs a token issued after OIDC sign-in and the email allowlist. Unauthenticated requests are
  rejected cheaply, and one instance at most bounds the worst case.

## The hard limit

The budget publishes spend to Pub/Sub. When reported spend reaches `budget_amount`, the
`billing-killswitch` function unlinks the billing account from the project, which stops every
paid service in it. This is a stop, not an alert.

- **Billing data lags** by several hours, so spend can pass the cap before the switch fires. Scale
  to zero and a single instance keep that overshoot to cents.
- **Unlinking is drastic.** The server stays down until you relink billing in the console, and
  you may need to `tofu apply` again. Keep nothing else in the project.

Figures were checked against Google's published free tiers in December 2026:
[Cloud Run](https://cloud.google.com/run/pricing),
[Secret Manager](https://cloud.google.com/secret-manager/pricing) and the
[free tier overview](https://docs.cloud.google.com/free/docs/free-cloud-features).
