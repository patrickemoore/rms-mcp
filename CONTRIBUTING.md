# Contributing

Bug reports and small fixes are welcome. For anything bigger, open an issue first so we can agree
on the approach before you write code.

## Set up

You need [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv sync
uv run pytest -m "not e2e" --cov   # unit tests, 90% branch coverage
uv run pytest -m e2e               # end-to-end tests against the fake RMS
```

No RMS account is needed: the tests run against a fake RMS API built from RMS's published spec.

## Checks a change must pass

CI runs these on every push; run them before you send a change.

```sh
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run python scripts/check_size.py && uv run vulture && uv run deptry .
```

- `ruff` with every rule on, line length 100.
- `mypy --strict` on source and tests.
- At most 100 lines per file and 20 per function.
- 90% branch coverage.
- No new output field without adding it to the allowlist in `src/rms_mcp/privacy.py` and the leak
  tests in `tests/privacy/`.

More detail is in [docs/development.md](docs/development.md).
