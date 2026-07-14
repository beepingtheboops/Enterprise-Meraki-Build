provider "meraki" {
  # Prefer supplying the key out-of-band rather than in a tfvars committed to git:
  #   export MERAKI_DASHBOARD_API_KEY=...        # provider reads this, or
  #   export TF_VAR_meraki_dashboard_api_key=... # feeds var below
  api_key = var.meraki_dashboard_api_key
}
