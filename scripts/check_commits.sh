#!/usr/bin/env bash
# Reject commits not authored by the maintainer (bots excepted) or carrying AI trailers.
set -euo pipefail
base="${1:-}"
head="${2:-HEAD}"
allowed="53632177+patrickemoore@users.noreply.github.com"
if [[ -z "$base" || "$base" =~ ^0+$ ]] || ! git cat-file -e "$base" 2>/dev/null; then
  range="$head"
else
  range="$base..$head"
fi
status=0
while read -r sha; do
  email=$(git log -1 --format='%ae' "$sha")
  name=$(git log -1 --format='%an' "$sha")
  if [[ "$name" == *"[bot]" ]]; then continue; fi
  if [[ "$email" != "$allowed" ]]; then
    echo "::error::$sha authored by $email, expected $allowed"
    status=1
  fi
  if git log -1 --format='%B' "$sha" | grep -Eiq 'co-authored-by|generated with|claude\.ai/code|claude-session|noreply@anthropic'; then
    echo "::error::$sha carries an AI attribution trailer"
    status=1
  fi
done < <(git rev-list --no-merges "$range")
exit $status
