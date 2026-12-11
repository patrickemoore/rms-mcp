#!/usr/bin/env bash
# One-time setup of a new Google Cloud project for infra/, meant to be pasted into Cloud Shell.
# Creates the project, links billing, keeps OpenTofu state in a bucket, and applies infra/ with
# deploy_service = false: secrets (empty), registry and the billing kill switch. No credentials.
# Usage: scripts/gcp-bootstrap.sh [PROJECT_ID] [BILLING_ACCOUNT]. Safe to run again with the same id.
set -euo pipefail
cd "$(dirname "$0")/.."

project="${1:-rms-mcp-$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')}"
billing="${2:-}"
region="${REGION:-us-central1}"

if [ -z "$billing" ]; then
  mapfile -t accounts < <(gcloud billing accounts list --filter=open=true --format='value(name.basename())')
  if [ ${#accounts[@]} -ne 1 ]; then
    echo "Found ${#accounts[@]} open billing accounts; pass one as the second argument." >&2
    exit 1
  fi
  billing="${accounts[0]}"
fi

if ! gcloud projects describe "$project" >/dev/null 2>&1; then
  gcloud projects create "$project" --name="rms-mcp"
fi
gcloud billing projects link "$project" --billing-account="$billing"
# A budget must use the billing account's currency. Cap at roughly USD 1 unless BUDGET_AMOUNT is set.
currency="$(gcloud billing accounts describe "$billing" --format='value(currencyCode)')"
case "$currency" in
  USD) amount="${BUDGET_AMOUNT:-1}" ;;
  CHF | EUR | GBP) amount="${BUDGET_AMOUNT:-0.8}" ;;
  *) amount="${BUDGET_AMOUNT:?Set BUDGET_AMOUNT to about USD 1 in $currency}" ;;
esac

# Workspace organisations often refuse allUsers and Google's budget agent; allow them on this
# project only (see docs/deploy.md). Skipped when the project has no organisation or folder.
if [ -n "$(gcloud projects describe "$project" --format='value(parent.type)')" ]; then
  gcloud services enable orgpolicy.googleapis.com --project "$project"
  printf 'name: projects/%s/policies/iam.allowedPolicyMemberDomains\nspec:\n  rules:\n  - allowAll: true\n' \
    "$project" >/tmp/rms-mcp-policy.yaml
  gcloud org-policies set-policy /tmp/rms-mcp-policy.yaml --billing-project "$project" || echo "Could not override the domain policy; see docs/deploy.md." >&2
fi

bucket="$project-tfstate"
if ! gcloud storage buckets describe "gs://$bucket" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://$bucket" --project "$project" --location "$region" \
    --uniform-bucket-level-access --public-access-prevention
  gcloud storage buckets update "gs://$bucket" --versioning
fi
printf 'terraform {\n  backend "gcs" {\n    bucket = "%s"\n  }\n}\n' "$bucket" >infra/backend_override.tf

if ! command -v tofu >/dev/null; then
  version=1.10.7
  curl --fail --silent --show-error --location -o /tmp/tofu.zip \
    "https://github.com/opentofu/opentofu/releases/download/v$version/tofu_${version}_linux_amd64.zip"
  mkdir -p "$HOME/.local/bin" && unzip -oq /tmp/tofu.zip tofu -d "$HOME/.local/bin"
  export PATH="$HOME/.local/bin:$PATH"
fi

# Enable the APIs with gcloud first: OpenTofu bills its calls to the new project, which needs
# Service Usage and Resource Manager on, and a new owner grant can take minutes to propagate.
gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com \
  cloudbilling.googleapis.com billingbudgets.googleapis.com --project "$project"

cd infra
if [ ! -f terraform.tfvars ]; then
  # Later runs of plain `tofu apply` (step 6 in docs/deploy.md) start from these values.
  printf 'project_id      = "%s"\nbilling_account = "%s"\nregion          = "%s"\nbudget_currency = "%s"\nbudget_amount   = %s\n' \
    "$project" "$billing" "$region" "$currency" "$amount" >terraform.tfvars
fi
tofu init -input=false -reconfigure
for attempt in 1 2 3 4 5; do
  if tofu apply -input=false -auto-approve \
    -var "project_id=$project" -var "billing_account=$billing" -var "region=$region" \
    -var "budget_currency=$currency" -var "budget_amount=$amount"; then
    break
  fi
  [ "$attempt" -lt 5 ] || exit 1
  echo "Apply failed (attempt $attempt); new projects need a few minutes for permissions. Retrying in 60s." >&2
  sleep 60
done
echo
echo "Done. Project: $project. Next: scripts/put-secrets.sh $project, then see docs/deploy.md step 6."
