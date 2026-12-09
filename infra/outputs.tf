output "mcp_url" {
  description = "Add this as a custom connector in Claude or ChatGPT."
  value       = "${local.public_url}/mcp"
}

output "oidc_redirect_uri" {
  description = "Register this as the redirect URI on your OIDC application."
  value       = "${local.public_url}/oauth/callback"
}

output "secrets_to_fill" {
  description = "Secret Manager secrets that need a value before deploy_service = true."
  value       = keys(local.secrets)
}
