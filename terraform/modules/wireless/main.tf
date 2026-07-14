terraform {
  required_providers {
    meraki = { source = "CiscoDevNet/meraki" }
  }
}

variable "network_id" { type = string }
variable "site" { type = any }
variable "wifi_psk" {
  type    = string
  default = "change-me-per-ssid"
}

locals {
  wireless = try(var.site.wireless, {})
  ssids    = { for s in try(local.wireless.ssids, []) : tostring(s.number) => s }

  # Map design intent -> provider enum values.
  auth_mode = {
    "802.1X"        = "8021x-radius"
    "psk"           = "psk"
    "click-through" = "open"
  }
  band_selection = {
    "5g"   = "5 GHz band only"
    "2.4g" = "2.4 GHz band only"
    "dual" = "Dual band operation"
  }
}

resource "meraki_wireless_ssid" "s" {
  for_each = local.ssids

  network_id            = var.network_id
  number                = tostring(each.value.number)
  name                  = each.value.name
  enabled               = true
  auth_mode             = local.auth_mode[each.value.auth]
  encryption_mode       = each.value.auth == "click-through" ? "open" : "wpa"
  wpa_encryption_mode   = "WPA2 only"
  psk                   = each.value.auth == "psk" ? var.wifi_psk : null
  ip_assignment_mode    = "Bridge mode"
  use_vlan_tagging      = true
  default_vlan_id       = each.value.vlan
  band_selection        = lookup(local.band_selection, try(each.value.band, "dual"), "Dual band operation")
  lan_isolation_enabled = try(each.value.isolated, false)
  splash_page           = each.value.auth == "click-through" ? "Click-through splash page" : "None"
  visible               = each.value.auth != "click-through" ? true : true
}

# One RF profile per site, tuned by the site's environment.
resource "meraki_wireless_rf_profile" "this" {
  count = try(local.wireless.rf_profile, "") != "" ? 1 : 0

  network_id               = var.network_id
  name                     = local.wireless.rf_profile
  band_selection_type      = "ap"
  client_balancing_enabled = true
  min_bitrate_type         = "band"

  ap_band_settings_band_operation_mode   = "dual"
  ap_band_settings_band_steering_enabled = true
  ap_band_settings_bands_enabled         = ["2.4", "5"]

  five_ghz_settings_channel_width = "auto"
  five_ghz_settings_min_bitrate   = 12
  five_ghz_settings_min_power     = 8
  five_ghz_settings_max_power     = 30

  two_four_ghz_settings_min_bitrate = 11
  two_four_ghz_settings_min_power   = 5
  two_four_ghz_settings_max_power   = 30
}
