# Hero image

`docs/hero.png` (2560 x 1280, GitHub's social-preview size at 2x) shows a real `balances_owing`
call. `docs/hero.py` starts the installed server over stdio against the fake RMS in `tests/fake_rms/`,
calls the tool, keeps two fields of each account so the reply fits, and screenshots the page with
Playwright. The figures are the fake's invented data, not a real property.

Redo it whenever the tool's output or the page changes:

```sh
PYTHONPATH=.:docs uv run python docs/hero.py
```

It needs Node with Playwright installed. Set the PNG as the repository's social preview in
Settings on github.com, since the API can't.
