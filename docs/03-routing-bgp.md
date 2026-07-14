# 03 — Routing & BGP

Routing in this build has three cooperating pieces: **eBGP** at the datacenter
edges, **iBGP over AutoVPN** across the SD-WAN fabric, and **OSPF** inside each
collapsed core. Understanding where one hands off to the next is the point of
the design, because Meraki draws hard lines between them.

## The three domains

```mermaid
flowchart LR
    subgraph EDGE["eBGP (edge)"]
        ISP1(("ISP-A / ISP-B"))
        DCF[("DC server-leaf<br/>AS 65100 / 65200")]
    end
    subgraph FAB["iBGP over AutoVPN (AS 65000)"]
        HQ1MX["HQ1 MX450"]
        DC2MX["DC2 MX250"]
        SPOKE["BR1 / BR2 / WH1 MX"]
    end
    subgraph CORE["OSPF area 0 (per DC)"]
        CSW["C9300X core stack<br/>SVIs"]
    end
    ISP1 -- eBGP --> HQ1MX
    DCF  -- eBGP --> HQ1MX
    HQ1MX <-. iBGP .-> DC2MX
    HQ1MX == iBGP/AutoVPN ==> SPOKE
    DC2MX == iBGP/AutoVPN ==> SPOKE
    HQ1MX -- "static default<br/>+ connected" --- CSW
```

## eBGP at the datacenter edges

Each hub MX (HQ1 MX450, DC2 MX250) runs eBGP in three directions:

- **To two upstream ISPs**, one per WAN uplink. The MX receives a default (and a
  filtered partial table) and advertises the site's public/NAT ranges.
- **To the in-DC server-leaf fabric** (a Nexus/ACI border, AS 65100 at HQ and
  65200 at DR) over the transit VLAN. The MX **learns** the datacenter prefixes
  by eBGP and — this is the useful part — **re-advertises them into iBGP over
  AutoVPN**, so every spoke reaches datacenter services through the fabric
  without static routes.

Meraki MX BGP specifics the design relies on (all current-firmware behavior):

- A single **org-wide AS number** (65000) is configured once and applied to
  every MX; the iBGP fabric shares it.
- eBGP neighbors are defined per-peer with neighbor IP, remote AS, source
  interface, optional **eBGP multihop**, and **MD5** authentication.
- Path control uses **AS-path prepend**, **MED**, **weight**, and communities.
  This build prefers WAN1 by weight and prepends twice on WAN2.
- Default timers are a 240 s hold / 80 s keepalive, negotiated to the lower of
  the two peers.
- **Routed-mode eBGP** (used here) requires a recent MX firmware train; eBGP
  over IPsec and the path attributes require the current release.

> Note the real constraint the design honors: the MX will re-advertise
> **eBGP-learned** routes into iBGP, but it does **not** redistribute arbitrary
> static routes into BGP. So datacenter reachability comes from the eBGP peering
> with the fabric, not from stitching statics into the overlay.

Example, straight from [`design/sites/hq1-seattle.yaml`](../design/sites/hq1-seattle.yaml):

```yaml
bgp:
  enabled: true
  as: 65000
  neighbors:
    - { ip: 100.64.10.1, remote_as: ISP_A, source_interface: wan1, ebgp_multihop: 1, md5: true }
    - { ip: 100.64.11.1, remote_as: ISP_B, source_interface: wan2, ebgp_multihop: 1, md5: true }
    - { ip: 10.10.100.2, remote_as: DC_FABRIC_HQ, source_interface: vlan100, ebgp_multihop: 2, md5: true, allow_transit: true }
  path_policy: { prefer_uplink: wan1, prepend_secondary: 2 }
```

## iBGP over AutoVPN (the fabric)

AutoVPN builds the IPsec overlay; **iBGP** rides inside it. HQ1 and DC2 are dual
**hubs**; BR1, BR2, and WH1 are **spokes** to both. iBGP sessions form
automatically between MX devices in the AutoVPN domain, so:

- Spokes learn datacenter and inter-site routes dynamically — no per-spoke
  static configuration, and new spokes converge on join.
- Dual hubs give path diversity: a spoke can reach a service via HQ1 or DC2, and
  SD-WAN policy steers latency-sensitive apps (VoIP, ERP) to the better hub.
- The two hubs peer iBGP with each other for a consistent view and DR failover.

Spokes therefore have `bgp.enabled: true` but **no eBGP neighbors** — the
validator warns if a spoke ever declares one, because that is almost always a
mistake in this topology.

## OSPF inside the collapsed core

At HQ1 and DC2 the **switch** does Layer 3. The C9300X core stack runs **OSPFv2
area 0** and owns an SVI per VLAN; OSPF carries the intra-site routes between the
core and datacenter-aggregation stacks. The core holds a **static default route
to the MX VIP** on the transit VLAN, and the MX carries everything beyond the
site.

This split exists because on Meraki, **MS switches speak OSPF** and **MX
appliances speak BGP**, and the MX does not run an IGP or redistribute between
IGP and BGP. The clean handoff is therefore: OSPF converges the inside, a static
default hands northbound traffic to the MX, and the MX's connected/eBGP-learned
routes are what the fabric advertises. Branches skip OSPF entirely — the MX is
the gateway and inter-VLAN routing happens on it.

## Failure behavior

| Failure | Result |
|---|---|
| One ISP at a hub | eBGP withdraws; traffic shifts to the other uplink (weight/prepend) |
| A whole hub (HQ1) | Spokes keep the DC2 iBGP paths; DR compute at DC2 serves |
| Branch primary WAN | SD-WAN fails to secondary WAN, then cellular |
| A core stack member | StackWise keeps the SVIs and OSPF up on the surviving member |

Continue with [switching & stacking](04-switching-stacking.md).
