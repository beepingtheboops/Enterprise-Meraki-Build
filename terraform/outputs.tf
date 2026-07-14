output "network_ids" {
  description = "Site code -> created Meraki network ID."
  value       = { for code, m in module.site_network : code => m.network_id }
}

output "site_count" {
  value = length(local.sites)
}

output "hub_sites" {
  description = "AutoVPN hubs (eBGP + iBGP)."
  value       = keys(local.hub_sites)
}
