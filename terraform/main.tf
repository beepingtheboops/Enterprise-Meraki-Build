# =============================================================================
# Enterprise Meraki Build — root module
# =============================================================================
# Reads the validated design (build/design.json) and provisions every site with
# for_each. No site, VLAN, subnet, or BGP peer is hardcoded here — change the
# intent in design/, re-run `meraki-build export`, and re-plan.
# =============================================================================

module "site_network" {
  source   = "./modules/site_network"
  for_each = local.sites

  organization_id = var.organization_id
  site            = each.value
}

module "appliance" {
  source   = "./modules/appliance"
  for_each = local.sites

  network_id  = module.site_network[each.key].network_id
  site        = each.value
  external_as = local.org.external_as
  md5_secret  = var.bgp_md5_secret
}

module "switching" {
  source   = "./modules/switching"
  for_each = local.core_sites # collapsed-core sites only

  network_id = module.site_network[each.key].network_id
  site       = each.value
  # core_serials supplied per environment once hardware is claimed.
}

module "wireless" {
  source   = "./modules/wireless"
  for_each = local.sites

  network_id = module.site_network[each.key].network_id
  site       = each.value
}
