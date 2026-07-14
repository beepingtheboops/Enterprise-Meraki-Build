terraform {
  required_providers {
    meraki = { source = "CiscoDevNet/meraki" }
  }
}

variable "network_id" { type = string }
variable "site" { type = any }
variable "external_as" { type = map(number) }
variable "md5_secret" {
  type    = string
  default = ""
}

locals {
  bgp = try(var.site.appliance.bgp, {})
  # On branch sites the MX is the L3 gateway, so every routed VLAN is an
  # appliance VLAN. The transit VLAN (100) is skipped — it exists only where a
  # collapsed core owns L3.
  branch_vlans = {
    for v in var.site.vlans : tostring(v.id) => v if v.id != 100
  }
}

# --- Inter-VLAN interfaces on the MX (branch L3 gateway) ---------------------
resource "meraki_appliance_vlan" "v" {
  for_each = var.site.is_hub ? {} : local.branch_vlans

  network_id      = var.network_id
  vlan_id         = tostring(each.value.id)
  name            = each.value.name
  subnet          = each.value.subnet
  appliance_ip    = each.value.gateway
  dhcp_handling   = "Run a DHCP server"
  dhcp_lease_time = "1 day"
  dns_nameservers = "upstream_dns"
}

# --- BGP -------------------------------------------------------------------
# Hubs peer eBGP to ISPs and the DC fabric; every MX runs iBGP over AutoVPN.
resource "meraki_appliance_vpn_bgp" "this" {
  count = try(local.bgp.enabled, false) ? 1 : 0

  network_id      = var.network_id
  enabled         = true
  as_number       = local.bgp.as
  ibgp_hold_timer = 240

  neighbors = [
    for n in try(local.bgp.neighbors, []) : {
      ip                      = n.ip
      remote_as_number        = var.external_as[n.remote_as]
      source_interface        = n.source_interface
      ebgp_multihop           = try(n.ebgp_multihop, 1)
      ebgp_hold_timer         = 180
      allow_transit           = try(n.allow_transit, false)
      ttl_security_enabled    = false
      authentication_password = try(n.md5, false) ? var.md5_secret : null
    }
  ]
}
