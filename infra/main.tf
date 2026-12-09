# Image pull-through and the identity Cloud Run runs as. The service itself is in run.tf.

locals {
  # Deterministic Cloud Run URL, so PUBLIC_URL and the OIDC redirect are known before the service exists.
  public_url = "https://rms-mcp-${data.google_project.this.number}.${var.region}.run.app"
}

resource "google_artifact_registry_repository" "ghcr" {
  repository_id = "ghcr"
  format        = "DOCKER"
  mode          = "REMOTE_REPOSITORY"
  remote_repository_config {
    docker_repository {
      custom_repository {
        uri = "https://ghcr.io"
      }
    }
  }
  cleanup_policy_dry_run = false
  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 2
    }
  }
  depends_on = [google_project_service.apis]
}

resource "google_service_account" "run" {
  account_id   = "rms-mcp-run"
  display_name = "rms-mcp Cloud Run"
  depends_on   = [google_project_service.apis]
}
