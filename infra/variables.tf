variable "project_id" {
  description = "A dedicated Google Cloud project for this server."
  type        = string
}

variable "billing_account" {
  description = "Billing account id (XXXXXX-XXXXXX-XXXXXX) linked to the project."
  type        = string
}

variable "region" {
  description = "Region for Cloud Run and the kill switch. us-central1, us-east1 or us-west1 keep storage free."
  type        = string
  default     = "us-central1"
}

variable "budget_amount" {
  description = "Monthly spend at which billing is detached from the project (hard stop)."
  type        = number
  default     = 1
}

variable "budget_currency" {
  description = "Currency of the billing account (a budget must use the account's currency)."
  type        = string
  default     = "USD"
}

variable "deploy_service" {
  description = "Create the Cloud Run service. Leave false until every secret has a version (see docs/deploy.md)."
  type        = bool
  default     = false
}

variable "image" {
  description = "Image under ghcr.io by digest (patrickemoore/rms-mcp@sha256:...). The remote repo caches a tag forever, so a tag would never update."
  type        = string
  default     = ""
  validation {
    condition     = var.image == "" || can(regex("^[a-z0-9._/-]+@sha256:[0-9a-f]{64}$", var.image))
    error_message = "Give the image by digest: patrickemoore/rms-mcp@sha256:<64 hex>."
  }
}

variable "rms_client_id" {
  description = "RMS REST API client id. The client password goes in Secret Manager, not here."
  type        = string
  default     = ""
  validation {
    condition     = !var.deploy_service || can(regex("^[1-9][0-9]*$", var.rms_client_id))
    error_message = "rms_client_id must be a positive whole number once deploy_service is true."
  }
}

variable "rms_agent_id" {
  description = "RMS REST API agent id. The agent password goes in Secret Manager, not here."
  type        = string
  default     = ""
  validation {
    condition     = !var.deploy_service || can(regex("^[1-9][0-9]*$", var.rms_agent_id))
    error_message = "rms_agent_id must be a positive whole number once deploy_service is true."
  }
}

variable "rms_module_type" {
  description = "RMS API module the credential is licensed for."
  type        = string
  default     = "datawarehouse"
}

variable "rms_base_url" {
  description = "Regional RMS REST API root, e.g. https://restapi12.rmscloud.com. Empty means discover it."
  type        = string
  default     = ""
}

variable "rms_region" {
  description = "RMS region (au, us, eu or cn) used to discover the API root. Empty means the server default (au)."
  type        = string
  default     = ""
  validation {
    condition     = contains(["", "au", "us", "eu", "cn"], var.rms_region)
    error_message = "rms_region must be au, us, eu, cn or empty."
  }
}

variable "extra_env" {
  description = "Other optional server settings, e.g. { RMS_MAX_RECORDS = \"2000\" }. Never put secrets here."
  type        = map(string)
  default     = {}
  validation {
    condition     = length(setintersection(keys(var.extra_env), ["RMS_CLIENT_PASSWORD", "RMS_AGENT_PASSWORD", "OIDC_CLIENT_SECRET", "SEAL_KEY"])) == 0
    error_message = "Secrets come from Secret Manager; remove them from extra_env."
  }
}

variable "show_guest_name" {
  description = "Include guest given name and surname in reservation results. All other guest data stays hidden."
  type        = bool
  default     = false
}

variable "operator_instructions" {
  description = "Optional text appended to the server instructions (what your ids and codes mean)."
  type        = string
  default     = ""
}

variable "oidc_issuer" {
  description = "OpenID Connect issuer users sign in with, e.g. https://accounts.google.com."
  type        = string
  default     = ""
  validation {
    condition     = !var.deploy_service || var.oidc_issuer != ""
    error_message = "Set oidc_issuer before deploy_service is true."
  }
}

variable "oidc_client_id" {
  description = "Client id of the OIDC application. Its secret goes in Secret Manager, not here."
  type        = string
  default     = ""
  validation {
    condition     = !var.deploy_service || var.oidc_client_id != ""
    error_message = "Set oidc_client_id before deploy_service is true."
  }
}

variable "oidc_require_verified_email" {
  description = "Refuse sign-ins without email_verified. Set false only for providers that omit it (Entra)."
  type        = bool
  default     = true
}

variable "session_days" {
  description = "Days a sign-in lasts before Claude or ChatGPT must sign in again (1 to 90)."
  type        = number
  default     = 7
  validation {
    condition     = var.session_days >= 1 && var.session_days <= 90 && floor(var.session_days) == var.session_days
    error_message = "session_days must be a whole number from 1 to 90."
  }
}

variable "allowed_emails" {
  description = "Email addresses allowed to use the server."
  type        = list(string)
  default     = []
}

variable "allowed_domains" {
  description = "Email domains whose verified users are allowed. Prefer allowed_emails where you can."
  type        = list(string)
  default     = []
  validation {
    condition     = !var.deploy_service || length(var.allowed_emails) + length(var.allowed_domains) > 0
    error_message = "Set allowed_emails or allowed_domains before deploy_service is true, or nobody can sign in."
  }
}
