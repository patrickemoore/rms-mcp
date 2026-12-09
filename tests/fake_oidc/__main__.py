"""Run the fake on a local port: ``python -m tests.fake_oidc 8766``."""

import sys

import uvicorn

from tests.fake_oidc import create_app

uvicorn.run(create_app(), host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
