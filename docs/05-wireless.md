# 05 — Wireless

## Access-point mix

The build spans both wireless families — **CW** (Catalyst Wireless, Wi-Fi 6E/7)
and **MR** (Meraki) — chosen per environment rather than one model everywhere:

| Model | Family | Where | Why |
|---|---|---|---|
| `CW9176I` | Wi-Fi 7 | HQ open-plan office | Highest throughput, dense client counts |
| `CW9166I` | Wi-Fi 6E | HQ/DC/BR meeting & office floors | 6 GHz capacity for modern clients |
| `CW9164I` | Wi-Fi 6E | Smaller offices, warehouse mezzanine | Cost-effective 6E |
| `CW9163E` | Wi-Fi 6E, external ant. | Warehouse high-ceiling, outdoor | Ruggedized, antenna flexibility |
| `MR57` | Wi-Fi 6 | HQ auditorium | Proven high-density in large rooms |
| `MR46` / `MR36` | Wi-Fi 6 | Branch general coverage | Solid coverage tier |
| `MR76` | Wi-Fi 6 outdoor | Warehouse yard / dock | Outdoor-rated coverage |

152 APs across the estate (see [BOM](hardware-bom.md)).

## RF profiles

RF is tuned per environment with a named profile per site, provisioned by the
Terraform [`wireless`](../terraform/modules/wireless) module as a
`meraki_wireless_rf_profile`:

| Profile | Site(s) | Character |
|---|---|---|
| `HQ-HighDensity` | HQ1 | Aggressive band steering to 5/6 GHz, tighter cells, higher min-bitrate to shed slow clients |
| `DC-Sparse` | DC2 | Sparse coverage for NOC/staging only |
| `Branch-Balanced` | BR1, BR2 | Balanced dual-band office coverage |
| `Warehouse-HighCeiling` | WH1 | High-ceiling AP mode, wider cells, 2.4 GHz retained for scanners |

Common levers: **band steering** to push capable clients up, a **minimum
bitrate** to evict stragglers, **client balancing** across APs, and per-band
min/max transmit power so auto-RF (RRM) stays inside sane bounds for the room.

## SSIDs

A consistent SSID set is applied, tagged into the matching VLAN in bridge mode:

| SSID | Auth | VLAN | Bands | Notes |
|---|---|---|---|---|
| `Meridian-Corp` | 802.1X (WPA2-Enterprise) | 30 | dual | Primary employee network, ISE-backed |
| `Meridian-Voice` | 802.1X | 20 | 5 GHz | Wireless handsets, QoS-tagged |
| `Meridian-Guest` | Click-through splash | 35 | dual | Internet-only, **LAN-isolated** |
| `Meridian-IoT` | PSK | 50 | 2.4 GHz | Headless IoT, **isolated** |
| `Meridian-Scanners` | PSK | 30 | 5 GHz | Warehouse handhelds/forklifts (WH1) |

The intent-to-provider mapping (e.g. `802.1X → 8021x-radius`,
`click-through → open + splash`, band names) lives in the Terraform module, so
the YAML stays human-readable. The validator enforces that every SSID tags a
VLAN the site actually defines — it caught exactly that error in DC2 during
development.

## Roaming & capacity

- **802.11r** fast transition and **802.11k/v** assisted roaming for the voice
  SSID keep call handoffs clean across a floor.
- **OKC / opportunistic key caching** reduces re-auth latency on the enterprise
  SSIDs.
- **802.11w** management-frame protection on the enterprise SSIDs.
- High-density rooms (HQ auditorium, BR floors) rely on the min-bitrate floor
  and band steering to keep airtime efficient rather than adding APs blindly.

Continue with [security & segmentation](06-security.md).
