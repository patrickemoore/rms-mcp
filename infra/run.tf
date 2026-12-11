# Cloud Run service: scale to zero, at most one instance, public (the app runs its own OAuth gate).

locals {
  instructions_dir = "/etc/rms-mcp"
  env = merge(
    var.extra_env,
    {
      PUBLIC_URL                  = local.public_url
      RMS_CLIENT_ID               = var.rms_client_id
      RMS_AGENT_ID                = var.rms_agent_id
      RMS_MODULE_TYPE             = var.rms_module_type
      RMS_SHOW_GUEST_NAME         = tostring(var.show_guest_name)
      OIDC_ISSUER                 = var.oidc_issuer
      OIDC_CLIENT_ID              = var.oidc_client_id
      ALLOWED_EMAILS              = join(",", var.allowed_emails)
      ALLOWED_DOMAINS             = join(",", var.allowed_domains)
      OIDC_REQUIRE_VERIFIED_EMAIL = tostring(var.oidc_require_verified_email)
      SESSION_DAYS                = tostring(var.session_days)
    },
    var.rms_base_url == "" ? {} : { RMS_BASE_URL = var.rms_base_url },
    var.rms_region == "" ? {} : { RMS_REGION = var.rms_region },
    var.operator_instructions == "" ? {} : { RMS_INSTRUCTIONS_FILE = "${local.instructions_dir}/instructions.md" },
  )
}

resource "google_cloud_run_v2_service" "this" {
  count               = var.deploy_service ? 1 : 0
  name                = "rms-mcp"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false
  lifecycle {
    precondition {
      condition     = var.image != ""
      error_message = "Set image to a digest before deploy_service = true."
    }
  }
  template {
    service_account                  = google_service_account.run.email
    max_instance_request_concurrency = 40
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.ghcr.repository_id}/${var.image}"
      args  = ["--remote", "--host", "0.0.0.0", "--port", "8080"]
      resources {
        limits            = { cpu = "1", memory = "512Mi" }
        cpu_idle          = true
        startup_cpu_boost = false
      }
      dynamic "env" {
        for_each = local.env
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = local.secrets
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.this[env.key].secret_id
              version = "latest"
            }
          }
        }
      }
      dynamic "volume_mounts" {
        for_each = local.instructions
        content {
          name       = "instructions"
          mount_path = local.instructions_dir
        }
      }
    }
    dynamic "volumes" {
      for_each = local.instructions
      content {
        name = "instructions"
        secret {
          secret = google_secret_manager_secret.instructions[volumes.key].secret_id
          items {
            path    = "instructions.md"
            version = "latest"
          }
        }
      }
    }
  }
  depends_on = [google_secret_manager_secret_iam_member.run, google_secret_manager_secret_iam_member.instructions]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.deploy_service ? 1 : 0
  name     = google_cloud_run_v2_service.this[0].name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
