# Development

## Checks

Every push to any branch runs one workflow, [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
The `All checks` job passes only when every other check passes; releases depend on it.

| Job | What it checks |
| --- | --- |
| Quality | `ruff check` (all rules, line length 100), `ruff format --check`, `mypy --strict`, file and function size limits (`scripts/check_size.py`: 100 lines per file, 20 per function), dead code (`vulture`), unused or missing dependencies (`deptry`), `actionlint`, `shellcheck` and `shfmt` on every script, commit authorship and no AI trailers since the merge-base with `main` (`scripts/check_commits.sh`) |
| Tests | `pytest -m "not e2e"` with 90% branch coverage on Linux, macOS and Windows, Python 3.12 and 3.14 |
| End to end | `pytest -m e2e`: the installed server as a real process against the fake RMS and fake OIDC provider (every test under `tests/e2e/`) |
| Bundle | The Claude Desktop extension validates, builds and answers an MCP `initialize` |
| Container | The image builds and answers an MCP `initialize` over HTTP (`scripts/smoke_container.sh`) |
| Infrastructure | `tofu fmt`, `tofu validate`, `tofu test` and `tflint` on `infra/` |

Run the same checks locally:

```sh
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run python scripts/check_size.py && uv run vulture && uv run deptry .
uv run pytest -m "not e2e" --cov && uv run pytest -m e2e
```

Third-party actions are pinned by commit SHA. Dependabot proposes updates weekly for Python
packages, actions, the Docker base image and the OpenTofu providers.

The provider lock file can't be made from a session (registry.opentofu.org is unreachable), so
[`tofu-lock.yml`](../.github/workflows/tofu-lock.yml) writes it and prints it base64 encoded
whenever `infra/versions.tf` changes. Commit it as `infra/.terraform.lock.hcl`.

## Releasing

1. Bump the version in `pyproject.toml`, `uv.lock`, `server.json` (two places),
   `packaging/mcpb/manifest.json` and `CITATION.cff` (with `date-released`), add a `## X.Y.Z`
   section to `CHANGELOG.md`, and ship it to `main` like any change. The release notes are that
   section.
2. Publish a GitHub release `vX.Y.Z` on `main` from github.com; that creates the tag.

The same workflow then re-runs every check and, only if all pass, publishes to PyPI (trusted
publishing, `pypi` environment), attaches the `.mcpb` bundle to a GitHub release, pushes the image
to GHCR and publishes `server.json` to the MCP Registry.

## Adding a check

Add the job to `ci.yml` and to the `needs` list of `All checks`. Release jobs need `checks`, so a
new check gates publishing automatically.

## Architecture diagram

`docs/architecture.svg` and its 2x copy `docs/architecture.png` are drawn by
`docs/architecture.py` in the house format (fixed 220 by 170 px grid, white card, Lucide and
Simple Icons logos inlined; sources in [icons/SOURCES.md](icons/SOURCES.md)). Edit the script and
run `uv run python docs/architecture.py`; the PNG needs Node with Playwright. Redraw it in the same
commit as any change that adds, removes or renames a component.

## Hero image

`docs/hero.png` is a real tool call against the fake RMS. [hero.md](hero.md) says how to redo it.
