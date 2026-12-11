# Plan-only checks with mocked providers: no Google Cloud account or credentials needed.

mock_provider "google" {
  mock_data "google_project" {
    defaults = { number = "123456789" }
  }
}

mock_provider "archive" {}

variables {
  project_id      = "demo-project"
  billing_account = "000000-000000-000000"
  rms_client_id   = "1"
  rms_agent_id    = "2"
  oidc_issuer     = "https://issuer.example"
  oidc_client_id  = "client"
  allowed_emails  = ["a@example.com", "b@example.com"]
}

run "secrets_first" {
  command = plan
  assert {
    condition     = length(google_cloud_run_v2_service.this) == 0
    error_message = "The service must wait until deploy_service is true."
  }
  assert {
    condition     = length(google_secret_manager_secret.this) == 4 && length(google_secret_manager_secret.instructions) == 0
    error_message = "Expected exactly the four credential secrets."
  }
  assert {
    condition     = output.mcp_url == "https://rms-mcp-123456789.us-central1.run.app/mcp"
    error_message = "Unexpected connector URL."
  }
}

run "service_env" {
  command = plan
  variables {
    deploy_service = true
    image          = "patrickemoore/rms-mcp@sha256:0000000000000000000000000000000000000000000000000000000000000000"
  }
  assert {
    condition     = google_cloud_run_v2_service.this[0].template[0].scaling[0].max_instance_count == 1
    error_message = "At most one instance keeps the bill at zero."
  }
  assert {
    condition = {
      for e in google_cloud_run_v2_service.this[0].template[0].containers[0].env : e.name => e.value if e.value != null
    }["ALLOWED_EMAILS"] == "a@example.com,b@example.com"
    error_message = "ALLOWED_EMAILS must be comma separated."
  }
  assert {
    condition     = toset([for e in google_cloud_run_v2_service.this[0].template[0].containers[0].env : e.name if length(e.value_source) > 0]) == toset(["RMS_CLIENT_PASSWORD", "RMS_AGENT_PASSWORD", "OIDC_CLIENT_SECRET", "SEAL_KEY"])
    error_message = "Every credential must come from Secret Manager."
  }
  assert {
    condition     = !contains([for e in google_cloud_run_v2_service.this[0].template[0].containers[0].env : e.name], "RMS_INSTRUCTIONS_FILE")
    error_message = "No instructions file unless the operator gives one."
  }
}

run "operator_instructions" {
  command = plan
  variables {
    deploy_service        = true
    show_guest_name       = true
    operator_instructions = "Payment mode 3 is direct bill."
  }
  assert {
    condition     = google_cloud_run_v2_service.this[0].template[0].volumes[0].secret[0].items[0].path == "instructions.md"
    error_message = "Instructions must be mounted as a file."
  }
  assert {
    condition = {
      for e in google_cloud_run_v2_service.this[0].template[0].containers[0].env : e.name => e.value if e.value != null
    } == merge({ for e in google_cloud_run_v2_service.this[0].template[0].containers[0].env : e.name => e.value if e.value != null }, { RMS_SHOW_GUEST_NAME = "true", RMS_INSTRUCTIONS_FILE = "/etc/rms-mcp/instructions.md" })
    error_message = "Guest name flag and instructions path must reach the server."
  }
}

run "nobody_allowed_is_refused" {
  command = plan
  variables {
    deploy_service = true
    image          = "patrickemoore/rms-mcp@sha256:0000000000000000000000000000000000000000000000000000000000000000"
    allowed_emails = []
  }
  expect_failures = [var.allowed_domains]
}

run "session_days_bounded" {
  command = plan
  variables {
    session_days = 365
  }
  expect_failures = [var.session_days]
}

run "ids_must_be_numbers" {
  command = plan
  variables {
    deploy_service = true
    image          = "patrickemoore/rms-mcp@sha256:0000000000000000000000000000000000000000000000000000000000000000"
    rms_agent_id   = "agent-7"
  }
  expect_failures = [var.rms_agent_id]
}

run "infra_first_needs_only_project_and_billing" {
  command = plan
  variables {
    rms_client_id  = ""
    rms_agent_id   = ""
    oidc_issuer    = ""
    oidc_client_id = ""
    allowed_emails = []
  }
  assert {
    condition     = length(google_cloud_run_v2_service.this) == 0
    error_message = "Without settings only the secrets, registry and kill switch are created."
  }
}

run "service_needs_settings" {
  command = plan
  variables {
    deploy_service = true
    image          = "patrickemoore/rms-mcp@sha256:0000000000000000000000000000000000000000000000000000000000000000"
    oidc_client_id = ""
  }
  expect_failures = [var.oidc_client_id]
}
