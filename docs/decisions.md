# Design decisions

Short records of choices made, and why. Newest at the bottom.

1. **Sibling of tanda-mcp.** Same stack (Python 3.12+, official MCP SDK 2.x, uv), layout and
   release flow as [tanda-mcp](https://github.com/patrickemoore/tanda-mcp), so the two servers
   feel like one family and can be added side by side in Claude.
2. **One workflow for checks and releases.** Release jobs live in `ci.yml`, run only on `v*` tags
   and need the aggregate `All checks` job, so nothing is published unless every check, end-to-end
   tests included, has passed on that exact commit.
3. **Size limits** (100 lines per file, 20 per function) and strict ruff/mypy are enforced in CI to
   keep the code easy to read.
4. **No copyright header per file (ruff CPY001 off).** The Apache-2.0 `LICENSE` covers the project.
5. **Dependencies arrive with their first import.** `deptry` fails CI on unused dependencies, so the
   scaffold depends only on `mcp`.
6. **Commit policy check.** CI rejects commits not authored by the maintainer's noreply identity
   (bots excepted) and commits carrying AI attribution trailers, to keep history clean.
7. **Read-only by construction.** The RMS client sends only `GET`, `POST` to a path ending in
   `/search`, and the `POST /authToken` login. `rms/guard.py` checks every request before it leaves
   and refuses `..` segments. There are no escape-hatch tools for arbitrary paths in 0.x.
8. **Allowlist, never blocklist.** `privacy.py` names every field each tool may return. Unknown or new
   RMS fields never pass through. Guest names are the only optional personal field, behind the
   operator's `RMS_SHOW_GUEST_NAME`; no tool argument can widen the output.
9. **Status filtering runs on the server.** RMS ignores the status filter in reservation searches, so
   `search_reservations` fetches the date window and filters `status` itself (case and spaces ignored).
10. **Fetch all pages, then page for the model.** Reservation searches walk RMS's 500-row pages up to
    `RMS_MAX_RECORDS` (default 5000) and then slice `offset`/`limit` for the model, so totals and status
    filters are exact. Past the cap the tool asks the model to narrow the window instead of truncating.
11. **In-house = `inhouseOnDate` plus same-day arrivals.** Each stay is then checked as
    `arrival <= day < departure`, so the result is right whether RMS reads the date as midnight or as
    the whole day. Room-nights reuse it: in house on the first night, plus arrivals in the period,
    each stay clipped to the period.
12. **One shared token, nothing else cached.** The token from `POST /authToken` is reused until five
    minutes before its `expiryDate` (50 minutes if RMS omits it), and replaced once on a `401`. Results
    are never cached.
13. **Reference hosting on Cloud Run with OpenTofu** (`infra/`), copied from tanda-mcp: scale to
    zero, one instance at most, a budget that detaches billing as a hard stop. Target USD 0 a month;
    see [cost.md](cost.md).
14. **Credentials never enter OpenTofu state.** OpenTofu creates empty Secret Manager secrets and the
    operator fills them with `scripts/put-secrets.sh`. The Cloud Run service is created only once
    `deploy_service = true`, because a revision that points at an empty secret fails to start.
15. **Operator instructions as a mounted file.** Cloud Run mounts files only from Secret Manager, so
    the optional instructions text is a fifth secret written by OpenTofu. It is not sensitive.
16. **Infra tested without a cloud account.** `tofu test` runs plan-only checks with mocked
    providers in CI: no service before secrets exist, every credential from Secret Manager, one
    instance at most, and an allowlist that can't be empty.
