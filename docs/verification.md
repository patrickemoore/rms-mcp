# Verification

What has been checked, how, and how you can check it yourself.

## Against the fake RMS (every push, in CI)

`tests/fake_rms` is a stand-in for the RMS REST API, built from RMS's public OpenAPI spec
(SwaggerHub `RMSHospitality/RMS_REST_API` 1.4.48.1) with invented data. It copies the quirks the
server has to handle: the status filter is ignored, a single reservation comes back as an array,
an empty search body is refused, and results are paged with `limit`/`offset`.

- **PII leak suite** (`tests/privacy`): every tool is called with arguments taken from its own
  schema, against records full of planted personal data. These include notes, card and pre-auth
  fields, custom fields, emails, phones, addresses, dates of birth, ID numbers and fields RMS does
  not document. The suite fails if any of it reaches a result, if guest names appear while they
  are off, if a tool takes an argument that could widen its output, or if anything writes.
- **End to end** (`tests/e2e`): `python -m rms_mcp` runs over stdio against the fake in another
  process. The test checks real results, a single token login, no writes and a clear 401 error.
  `scripts/verify_live.py` is also run against the fake.

## Against a real RMS account

```sh
export RMS_CLIENT_ID=... RMS_CLIENT_PASSWORD=... RMS_AGENT_ID=... RMS_AGENT_PASSWORD=...
uv run python scripts/verify_live.py
```

The script calls every tool once, read-only, for the first active property around today. Set
`RMS_VERIFY_DAY=YYYY-MM-DD` to check around another day. It prints a table of pass or fail, the
shape of each answer and a privacy scan (anything shaped like an email or card number). It never
prints records, so the table is safe to paste below.

| Date | Account | Result |
| --- | --- | --- |
| Not yet run | | Waiting for RMS API credentials |
