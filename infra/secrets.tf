# Secret Manager holds the credentials. OpenTofu creates the empty secrets and grants access; you add
# each value with gcloud (scripts/put-secrets.sh), so no credential ever lands in the state file.

locals {
  # Secret id => environment variable the server reads.
  secrets = {
    rms-client-password        = "RMS_CLIENT_PASSWORD"
    rms-agent-password         = "RMS_AGENT_PASSWORD"
    rms-mcp-oidc-client-secret = "OIDC_CLIENT_SECRET"
    rms-mcp-seal-key           = "SEAL_KEY"
  }
  instructions = var.operator_instructions == "" ? {} : { rms-mcp-instructions = var.operator_instructions }
}

resource "google_secret_manager_secret" "this" {
  for_each  = local.secrets
  secret_id = each.key
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_iam_member" "run" {
  for_each  = local.secrets
  secret_id = google_secret_manager_secret.this[each.key].id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.run.email}"
}

# Operator instructions are not secret, but Cloud Run can only mount files from Secret Manager.
resource "google_secret_manager_secret" "instructions" {
  for_each  = local.instructions
  secret_id = each.key
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "instructions" {
  for_each    = local.instructions
  secret      = google_secret_manager_secret.instructions[each.key].id
  secret_data = each.value
}

resource "google_secret_manager_secret_iam_member" "instructions" {
  for_each  = local.instructions
  secret_id = google_secret_manager_secret.instructions[each.key].id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.run.email}"
}
