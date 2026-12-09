# Development

## Checks

Every push and pull request runs one workflow, [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
The `All checks` job passes only when every other check passes; releases depend on it.

| Job | What it checks |
| --- | --- |
| Quality | `ruff check` (all rules), `ruff format --check`, `mypy --strict`, file and function size limits (`scripts/check_size.py`: 100 lines per file, 20 per function), dead code (`vulture`), unused or missing dependencies (`deptry`), commit authorship and no AI trailers (`scripts/check_commits.sh`) |
| Tests | `pytest` with 90% branch coverage on Linux, macOS and Windows, Python 3.12 and 3.14, end-to-end tests included |
| Bundle | The Claude Desktop extension validates, builds and answers an MCP `initialize` |
| Container | The image builds and answers an MCP `initialize` over HTTP (`scripts/smoke_container.sh`) |

Run the same checks locally:

```sh
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run python scripts/check_size.py && uv run vulture && uv run deptry .
uv run pytest --cov
```

Third-party actions are pinned by commit SHA. Dependabot proposes updates weekly for Python
packages, actions and the Docker base image.

## Releasing

1. Bump the version in `pyproject.toml`, `server.json` (two places) and
   `packaging/mcpb/manifest.json`, then merge.
2. Tag `vX.Y.Z` on `main` and push the tag.

The same workflow then re-runs every check and, only if all pass, publishes to PyPI (trusted
publishing, `pypi` environment), attaches the `.mcpb` bundle to a GitHub release, pushes the image
to GHCR and publishes `server.json` to the MCP Registry.

## Adding a check

Add the job to `ci.yml` and to the `needs` list of `All checks`. Release jobs need `checks`, so a
new check gates publishing automatically.

## Architecture diagram

`docs/architecture.svg` is drawn by `docs/architecture.py` on a fixed grid, with the icons in
`docs/icons/` inlined. Edit the script and run `uv run python docs/architecture.py` to redraw it.
