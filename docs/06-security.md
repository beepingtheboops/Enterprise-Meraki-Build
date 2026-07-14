# 06 — Security & segmentation

Security in this build is layered: segment the network, authenticate everything
that connects, inspect what crosses the edge, and filter DNS before it leaves.

## Segmentation

The uniform VLAN plan (see [addressing](02-addressing.md)) is the base of the
model. Three VLAN classes are **isolated** by policy everywhere they appear:

- **Guest (35)** — internet-only, no lateral reach into corporate VLANs,
  bandwidth-capped, behind a click-through splash.
- **IoT / sensors (50)** — headless devices that should never initiate to user
  or server VLANs; allowed only to their cloud/collector endpoints.
- **Cameras (60)** — MV cameras isolated from everything except the management
  and NVR/cloud-archive paths.

Isolation is enforced with **MX group policies** and **L3/L7 firewall rules**,
and the validator flags any VLAN whose role is guest/IoT/camera but which isn't
marked isolated — so the intent can't silently regress.

Where Catalyst switches are deployed, **Adaptive Policy** (SGT-based
micro-segmentation) is available to enforce group-to-group intent independent of
IP, which scales better than ACLs as the estate grows.

## Authentication

- **Wired 802.1X / MAB** against **Cisco ISE**, with Meraki Access Manager as a
  local RADIUS option. Successful auth assigns the endpoint's VLAN/policy
  dynamically; failure drops to a restricted or guest VLAN.
- **Wireless WPA2/WPA3-Enterprise (802.1X)** on `Meridian-Corp` and
  `Meridian-Voice`; PSK only for isolated IoT/scanner SSIDs.
- **Dashboard administration** via SAML SSO with role-based access and
  scheduled configuration change alerts.

## Edge inspection (MX)

Each MX runs the Advanced Security feature set:

- **IDS/IPS** (Snort-based) in prevention mode at the datacenter edges.
- **AMP** anti-malware on file transfers.
- **Content filtering** by category, and geo-IP firewalling on inbound.
- **L3/L7 firewall** — default-deny inbound, application-aware egress rules.
- **Site-to-site VPN** is AutoVPN/IPsec across the fabric; client VPN
  terminates on the hubs where required.

## DNS-layer security

All recursive DNS is pointed at **Cisco Umbrella (SIG)**, so name resolution is
filtered for malware, phishing, and C2 domains before a connection is ever
attempted — protection that follows roaming laptops off-network too. This pairs
with local internet breakout at the branches: SaaS traffic exits locally but
stays inside the Umbrella/SIG policy rather than being backhauled.

## Segmentation summary

```mermaid
flowchart LR
    U["Users 10/20/30"] -->|permit| SRV["Servers 40"]
    U -->|permit| INETU["Internet (filtered)"]
    G["Guest 35"] -->|internet only| INETG["Internet"]
    G -. blocked .-> SRV
    IOT["IoT 50"] -->|collector only| CLOUD["Sensor cloud"]
    IOT -. blocked .-> U
    MV["Cameras 60"] -->|mgmt/NVR only| NVR["Vault / cloud archive"]
    MV -. blocked .-> U
    classDef iso fill:#7d1c1c,stroke:#4d0808,color:#fff;
    class G,IOT,MV iso;
```

Continue with [IoT & cameras](07-iot-mt-mv.md).
