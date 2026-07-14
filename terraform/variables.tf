variable "meraki_dashboard_api_key" {
  description = "Meraki Dashboard API key (org admin). Never commit this."
  type        = string
  sensitive   = true
}

variable "organization_id" {
  description = "Target Meraki organization ID (from the Dashboard / API)."
  type        = string
}

variable "design_file" {
  description = "Path to the JSON emitted by `meraki-build export` (the source of truth)."
  type        = string
  default     = "../build/design.json"
}

variable "bgp_md5_secret" {
  description = "MD5 secret applied to eBGP sessions that request it."
  type        = string
  sensitive   = true
  default     = ""
}
