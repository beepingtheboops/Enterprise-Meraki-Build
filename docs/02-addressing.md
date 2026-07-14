# 02 — Addressing

## Plan

The organization owns `10.0.0.0/8`. Each site gets a clean `/16`, which leaves
enormous headroom and makes a source obvious from its address (10.**site**.x.x):

| Site | Supernet |
|---|---|
| HQ1 — Seattle | `10.10.0.0/16` |
| DC2 — Ashburn | `10.20.0.0/16` |
| BR1 — Chicago | `10.30.0.0/16` |
| BR2 — Austin | `10.40.0.0/16` |
| WH1 — Reno | `10.50.0.0/16` |

Within each `/16`, VLAN subnets are allocated by **best-fit VLSM**: you declare
a host count and the allocator picks the smallest block that fits, largest
requests first, so the remaining space stays contiguous for growth. Addressing
is never hand-typed, so it can't overlap or drift — and the plan is
deterministic, so a diff of the design is a diff of the addressing.

## VLAN scheme

One scheme applies everywhere; not every site instantiates every VLAN.

| VLAN | Name | Role | DHCP | Isolated |
|---|---|---|---|---|
| 10 | DATA | Wired users | server | |
| 20 | VOICE | IP phones | server | |
| 30 | WLAN-CORP | Corporate wireless | server | |
| 35 | WLAN-GUEST | Guest wireless | server | ✓ |
| 40 | SERVERS | Datacenter compute | relay | |
| 50 | IOT-MT | Sensors / IoT | server | ✓ |
| 60 | CAMERAS-MV | Physical security | server | ✓ |
| 99 | MGMT | Infrastructure management | server | |
| 100 | TRANSIT | Core↔MX point-to-point | none | |

VLAN 100 exists only at the collapsed-core sites, where it carries the transit
link between the core stack and the MX. Branches route on the MX directly and
have no transit VLAN.

## Generated subnet plan

Produced by `meraki-build plan` (excerpt for the two datacenter sites — note how
the 1,000–1,200-host segments at HQ1 land on `/21`–`/22` automatically):

```
HQ1  10.10.0.0/16  (Seattle HQ + Primary DC)
  vlan  name         subnet             gateway          usable
    10  DATA         10.10.8.0/22       10.10.8.1          1022
    20  VOICE        10.10.16.0/24      10.10.16.1          254
    30  WLAN-CORP    10.10.0.0/21       10.10.0.1          2046
    35  WLAN-GUEST   10.10.17.0/24      10.10.17.1          254
    40  SERVERS      10.10.12.0/22      10.10.12.1         1022
    50  IOT-MT       10.10.18.0/24      10.10.18.1          254
    60  CAMERAS-MV   10.10.19.0/24      10.10.19.1          254
    99  MGMT         10.10.20.0/24      10.10.20.1          254
   100  TRANSIT      10.10.21.0/29      10.10.21.1            6

DC2  10.20.0.0/16  (Ashburn Secondary DC / DR)
  vlan  name         subnet             gateway          usable
    10  DATA         10.20.8.0/24       10.20.8.1           254
    30  WLAN-CORP    10.20.9.0/24       10.20.9.1           254
    40  SERVERS      10.20.0.0/21       10.20.0.1          2046
    50  IOT-MT       10.20.12.0/26      10.20.12.1           62
    60  CAMERAS-MV   10.20.10.0/24      10.20.10.1          254
    99  MGMT         10.20.11.0/24      10.20.11.1          254
   100  TRANSIT      10.20.12.64/29     10.20.12.65           6
```

Run `meraki-build plan` for all five sites.

## Sizing rules

- **Default segment** is `/24` (254 usable) unless the site overrides the host
  count in `vlan_overrides`.
- **Host count → prefix** uses the standard usable-host math
  (`2^(32-prefix) − 2`): 500 → `/23`, 1,000 → `/22`, 1,500 → `/21`.
- **Transit** links are `/29` — a point-to-point that never grows.
- Reserved growth: because each site is a full `/16` and allocation is packed
  best-fit from the low end, there is always a large contiguous block free at
  the top of the site for new segments.

## DHCP & DNS

Client VLANs run a Meraki DHCP server on the L3 gateway for that VLAN (the core
stack at DC sites, the MX at branches). The SERVERS VLAN uses DHCP **relay** to
the datacenter's IPAM/DDI. Upstream DNS is Cisco Umbrella (see
[security](06-security.md)), so recursive lookups are filtered at the resolver.

Continue with [routing & BGP](03-routing-bgp.md).
