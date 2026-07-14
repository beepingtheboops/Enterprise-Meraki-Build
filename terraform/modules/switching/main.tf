terraform {
  required_providers {
    meraki = { source = "CiscoDevNet/meraki" }
  }
}

variable "network_id" { type = string }
variable "site" { type = any }

# Serials of the collapsed-core stack members. Supplied per environment (the
# claimed stack master owns the SVIs). Left empty here so the plan is inert
# until real hardware is claimed; the resource shape is still validated.
variable "core_serials" {
  type    = list(string)
  default = []
}

locals {
  # SVIs live on the core stack for collapsed-core sites (hubs/DCs).
  svi_vlans = length(var.core_serials) > 0 ? {
    for v in var.site.vlans : tostring(v.id) => v if v.id != 100
  } : {}
  transit_gw = cidrhost(var.site.supernet, 0) # placeholder anchor; see note
}

# --- OSPFv2 backbone on the collapsed core ----------------------------------
resource "meraki_switch_routing_ospf" "this" {
  count = length(try(var.site.core, {})) > 0 ? 1 : 0

  network_id                 = var.network_id
  enabled                    = true
  hello_timer_in_seconds     = 10
  dead_timer_in_seconds      = 40
  md5_authentication_enabled = false

  areas = [
    {
      area_id   = "0"
      area_name = "Backbone"
      area_type = "normal"
    }
  ]
}

# --- Layer-3 SVIs on the core stack -----------------------------------------
resource "meraki_switch_routing_interface" "svi" {
  for_each = local.svi_vlans

  serial            = var.core_serials[0]
  name              = "SVI-${each.value.name}"
  vlan_id           = each.value.id
  interface_ip      = each.value.gateway
  subnet            = each.value.subnet
  default_gateway   = each.value.gateway
  mode              = "vlan"
  multicast_routing = "disabled"
  uplink_v4         = false
}
