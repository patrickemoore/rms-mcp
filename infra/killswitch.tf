# Hard spending limit: budget -> Pub/Sub -> function that detaches billing from the project.

resource "google_pubsub_topic" "budget" {
  name       = "billing-budget"
  depends_on = [google_project_service.apis]
}

resource "google_billing_budget" "cap" {
  billing_account = var.billing_account
  display_name    = "rms-mcp hard cap"
  budget_filter {
    projects = ["projects/${data.google_project.this.number}"]
  }
  amount {
    specified_amount {
      currency_code = var.budget_currency
      # The API omits zero fields, so leave them null to avoid a permanent diff.
      units = var.budget_amount >= 1 ? tostring(floor(var.budget_amount)) : null
      nanos = var.budget_amount % 1 > 0 ? floor(var.budget_amount % 1 * 1e9) : null
    }
  }
  threshold_rules {
    threshold_percent = 0.5
  }
  threshold_rules {
    threshold_percent = 1.0
  }
  all_updates_rule {
    pubsub_topic   = google_pubsub_topic.budget.id
    schema_version = "1.0"
  }
}

resource "google_service_account" "killswitch" {
  account_id   = "billing-killswitch"
  display_name = "Detaches billing when the budget is spent"
  depends_on   = [google_project_service.apis]
}

resource "google_project_iam_member" "killswitch" {
  project = var.project_id
  role    = "roles/billing.projectManager"
  member  = "serviceAccount:${google_service_account.killswitch.email}"
}

resource "google_storage_bucket" "source" {
  name                        = "${var.project_id}-killswitch-src"
  location                    = upper(var.region)
  uniform_bucket_level_access = true
  force_destroy               = true
}

data "archive_file" "killswitch" {
  type        = "zip"
  source_dir  = "${path.module}/killswitch"
  output_path = "${path.module}/.build/killswitch.zip"
  excludes    = ["__init__.py", "__pycache__"]
}

resource "google_storage_bucket_object" "killswitch" {
  name   = "killswitch-${data.archive_file.killswitch.output_md5}.zip"
  bucket = google_storage_bucket.source.name
  source = data.archive_file.killswitch.output_path
}

resource "google_cloudfunctions2_function" "killswitch" {
  name     = "billing-killswitch"
  location = var.region
  build_config {
    runtime     = "python313"
    entry_point = "stop_billing"
    source {
      storage_source {
        bucket = google_storage_bucket.source.name
        object = google_storage_bucket_object.killswitch.name
      }
    }
  }
  service_config {
    max_instance_count    = 1
    available_memory      = "256M"
    service_account_email = google_service_account.killswitch.email
    environment_variables = { PROJECT_ID = var.project_id }
  }
  event_trigger {
    trigger_region        = var.region
    event_type            = "google.cloud.pubsub.topic.v1.messagePublished"
    pubsub_topic          = google_pubsub_topic.budget.id
    retry_policy          = "RETRY_POLICY_RETRY"
    service_account_email = google_service_account.killswitch.email
  }
  depends_on = [google_project_service.apis, google_project_iam_member.function_build]
}

# The Eventarc trigger calls the function as this service account, so it needs run.invoker on it.
resource "google_cloud_run_v2_service_iam_member" "killswitch_invoker" {
  name     = google_cloudfunctions2_function.killswitch.service_config[0].service
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.killswitch.email}"
}
