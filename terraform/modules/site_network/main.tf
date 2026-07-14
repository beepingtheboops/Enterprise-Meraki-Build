terraform {
  required_providers {
    meraki = { source = "CiscoDevNet/meraki" }
  }
}

variable "organization_id" { type = string }
variable "site" { type = any } # one site object from design.json

locals {
  # Every site carries the full product mix in this reference estate.
  product_types = ["appliance", "switch", "wireless", "camera", "sensor"]
}

resource "meraki_network" "this" {
  organization_id = var.organization_id
  name            = "${var.site.code}-meridian"
  notes           = var.site.name
  time_zone       = var.site.timezone
  product_types   = local.product_types
  tags            = [var.site.role, var.site.code, var.site.is_hub ? "hub" : "spoke"]
}

output "network_id" {
  value = meraki_network.this.id
}
