# 01 — Architecture

## The estate

Meridian Corporation runs five sites in two roles: two **hub** sites that
anchor the WAN and hold the datacenter compute, and three **spoke** sites that
consume services over the fabric.

| Code | Site | Role | Why it exists in the design |
|---|---|---|---|
| HQ1 | Seattle | Headquarters + primary datacenter | The reference **collapsed core**; dual-ISP eBGP edge; AutoVPN hub #1 |
| DC2 | Ashburn | Secondary datacenter / DR | Second collapsed core and AutoVPN hub, geographically diverse for DR |
| BR1 | Chicago | Large regional office | HA branch pattern with a two-tier access stack |
| BR2 | Austin | Branch | Single-appliance branch with cellular failover |
| WH1 | Reno | Distribution warehouse | Ruggedized/outdoor profile: high-ceiling Wi-Fi, dense IoT and cameras |

Five sites is deliberate: it is enough to show a **dual-hub** SD-WAN fabric
(not just hub-and-one-spoke), two independent collapsed cores, three distinct
branch archetypes, and every product family placed where it genuinely belongs.

## Design principles

The build follows a handful of principles that a reviewer can check against the
config:

**Intent before addresses.** The [`design/`](../design/) YAML declares *what*
each segment needs. The tooling derives the *how* — subnets, gateways, the BOM,
the diagrams. This keeps the reviewable surface small and the artifacts honest.

**A clear L3 demarcation.** Where a site has a collapsed core (HQ1, DC2), Layer 3
lives on the **switch** (SVIs + OSPF) and the MX is the WAN/security edge with a
static default pointing at it. Where a site is a branch (BR1, BR2, WH1), the
**MX is the L3 gateway** and the switches are Layer 2. This boundary is a real
Meraki constraint — MS runs OSPF, MX runs BGP, and the MX does not redistribute
between an IGP and BGP — so the design respects it rather than pretending
otherwise. See [routing](03-routing-bgp.md).

**Consistency across sites.** One VLAN plan, one naming convention, one tagging
scheme, applied everywhere and enforced by the validator. A tech who knows one
site knows them all.

**Blast-radius isolation.** Guest, IoT (MT), and camera (MV) VLANs are isolated
by policy; the segmentation model is uniform so an exposure at one site is not a
surprise at another. See [security](06-security.md).

## The collapsed core

A traditional three-tier campus separates core, distribution, and access. At
Meridian's scale, the core and distribution layers are **collapsed** into a
single high-capacity switch stack per datacenter site:

```mermaid
flowchart TB
    MX["MX450 (HA)<br/>WAN / security edge<br/>eBGP + AutoVPN"]
    CORE["HQ1-CORE<br/>C9300X-48HX x2 (StackWise 1T)<br/>collapsed core &bull; SVIs &bull; OSPF a0"]
    AGG["HQ1-DCAGG<br/>MS425-16 x2 (flexible stack)<br/>server-leaf / hypervisors"]
    A1["HQ1-ACC-1<br/>MS130-48X x4"]
    A2["HQ1-ACC-2<br/>MS130-48X x3"]
    A3["HQ1-ACC-3<br/>MS130-48 x2"]
    MX == "2x10G LACP (VLAN100 transit)" ==> CORE
    CORE --> AGG
    CORE --> A1
    CORE --> A2
    CORE --> A3
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```

The core stack owns every SVI and does all inter-VLAN routing. Access stacks
dual-home into the core with 10G uplinks. The MX connects to the core over a
small **transit VLAN (100)** and provides the default route, IDS/IPS, content
filtering, and the SD-WAN overlay. Datacenter aggregation (an MS425 flexible
stack) hangs off the core for the server-leaf fabric, SAN, and hypervisors.

Collapsing the core is the right trade at this scale: it removes a tier of
devices, cabling, and latency while keeping full L3 capability and stack-level
redundancy. The two datacenter cores are identical by design, so DR failover is
predictable.

## What each layer runs

| Layer | Hardware | Function |
|---|---|---|
| WAN / security edge | MX450 / MX250 / MX95 / MX85 / MX75 | eBGP, AutoVPN/SD-WAN, IDS/IPS, content filtering, VPN |
| Collapsed core (DC sites) | C9300X-48HX stack | Inter-VLAN routing (SVIs), OSPF area 0, 10G access aggregation |
| DC aggregation (DC sites) | MS425-16 flexible stack | 10/40G to server-leaf fabric, SAN, hypervisors |
| Access | MS130 stacks, MS120 (small IDFs) | 802.1X, PoE for APs/cameras/phones, voice VLAN |
| Wireless | CW9176 / CW9166 / CW9164 / CW9163E / MR57 / MR46 / MR36 / MR76 | Corp/voice/guest/IoT SSIDs, RF profiles per environment |
| Sensing | MT10/11/12/14/15/20/30/40 | Temperature, leak, air quality, door, power, buttons |
| Cameras | MV13/22X/32/52/63X/72X/93/02 | 4K interior, fisheye, outdoor dome, edge analytics |

Continue with [addressing](02-addressing.md).
