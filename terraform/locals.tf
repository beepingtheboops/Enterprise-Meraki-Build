# Load the validated design emitted by `meraki-build export`. This JSON is the
# single source of truth; nothing below hardcodes a site, VLAN, or subnet.
locals {
  design = jsondecode(file(var.design_file))

  org      = local.design.organization
  sites    = local.design.sites # map keyed by site code
  vlanplan = { for v in local.design.vlan_plan : v.id => v }

  # Only hub sites peer eBGP; both hubs run BGP over the AutoVPN fabric.
  hub_sites = { for code, s in local.sites : code => s if s.is_hub }

  # Sites that have a collapsed core (L3 on the switch stack via OSPF).
  core_sites = { for code, s in local.sites : code => s if length(try(s.core, {})) > 0 }

  # Flatten (site, vlan) into a single map so appliance VLANs can be created
  # with one for_each keyed by "SITE:VLAN".
  site_vlans = merge([
    for code, s in local.sites : {
      for v in s.vlans : "${code}:${v.id}" => merge(v, { site = code })
    }
  ]...)
}
