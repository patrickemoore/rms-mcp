#!/usr/bin/env bash
# Add a value to each Secret Manager secret that infra/ created. Values are read from the
# terminal without echo (or generated), piped straight to gcloud, and never written to disk.
# Usage: scripts/put-secrets.sh PROJECT_ID [secret-id ...]   (default: all four)
set -euo pipefail

project="${1:?usage: $0 PROJECT_ID [secret-id ...]}"
shift
secrets=("$@")
if [ ${#secrets[@]} -eq 0 ]; then
  secrets=(rms-client-password rms-agent-password rms-mcp-oidc-client-secret rms-mcp-seal-key)
fi

put() {
  gcloud secrets versions add "$1" --project "$project" --data-file=- >/dev/null
  echo "added a version to $1"
}

for id in "${secrets[@]}"; do
  if [ "$id" = rms-mcp-seal-key ]; then
    # 32 random bytes, base64. Replacing it later signs every user out.
    head -c 32 /dev/urandom | base64 | tr -d '\n' | put "$id"
  else
    read -r -s -p "Value for $id: " value
    echo
    printf '%s' "$value" | put "$id"
    unset value
  fi
done
