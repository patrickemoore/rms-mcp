"""Run the fake on a local port: ``python -m tests.fake_rms 8765``."""

import sys

import uvicorn

from tests.fake_rms import create_app

uvicorn.run(create_app(), host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
