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
