terraform {
  required_version = ">= 1.3"

  required_providers {
    meraki = {
      # Official, actively-maintained Cisco Meraki provider.
      # (The older cisco-open/meraki provider was deprecated in Jan 2026.)
      source  = "CiscoDevNet/meraki"
      version = "~> 1.12"
    }
  }
}
