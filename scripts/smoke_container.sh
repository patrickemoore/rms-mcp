#!/usr/bin/env bash
# Start the image in HTTP mode and check it answers an MCP initialize request.
set -euo pipefail
image="$1"
docker run --rm "$image" --version
docker run -d --name smoke -p 8000:8000 \
  -e RMS_CLIENT_ID=1 -e RMS_CLIENT_PASSWORD=x -e RMS_AGENT_ID=1 -e RMS_AGENT_PASSWORD=x "$image" --http --host 0.0.0.0 >/dev/null
trap 'docker logs smoke; docker rm -f smoke >/dev/null' EXIT
body='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}'
for _ in $(seq 1 30); do
  if out=$(curl --fail --silent --show-error -X POST http://127.0.0.1:8000/mcp -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' -d "$body"); then
    if grep -q '"rms-mcp"' <<<"$out"; then
      echo "container OK"
      exit 0
    fi
  fi
  sleep 1
done
echo "container did not answer initialize" >&2
exit 1
