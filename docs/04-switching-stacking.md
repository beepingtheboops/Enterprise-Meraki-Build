# 04 — Switching & stacking

## Stack types in this build

Meraki offers more than one way to stack, and the design uses each where it
fits:

- **Physical stacking** — dedicated high-speed stack ports in a ring. Used for
  the collapsed core (**C9300X**, StackWise up to ~1 Tbps) and for access
  (**MS130**, 100G stack). A physical stack presents one control plane and
  survives the loss of any member.
- **Flexible stacking** — front-panel ports used as stack links, on the
  **MS425** aggregation switches. This suits the datacenter-aggregation tier,
  where 10/40G port density matters more than a dedicated stack bus.
- **Single switches** — small IDFs (the warehouse dock, `MS120-8LP`) that don't
  warrant a stack.

Physical stacks in this estate stay within a single wiring closet/row and are
kept to sensible member counts (the platforms support up to eight); access
stacks dual-home to the core with redundant 10G uplinks so no single uplink or
member is a chokepoint.

## Per-site switching

| Site | Core / aggregation | Access |
|---|---|---|
| HQ1 | `C9300X-48HX` ×2 collapsed core + `MS425-16` ×2 DC-agg | `MS130-48X` ×4, ×3; `MS130-48` ×2 |
| DC2 | `C9300X-48HX` ×2 collapsed core + `MS425-16` ×2 DC-agg | `MS130-48X` ×2 |
| BR1 | — (MX is L3 gateway) | `MS130-48X` ×3 (MDF), `MS130-48` ×2 (IDF-2) |
| BR2 | — | `MS130-48` ×2 |
| WH1 | — | `MS130-48X` ×2 (MDF), `MS120-8LP` ×1 (dock) |

## Collapsed core L3

At the datacenter sites the core stack is the routing heart of the site:

- One **SVI per VLAN**, so inter-VLAN routing happens at line rate on the stack.
- **OSPFv2 area 0** between the core and the DC-aggregation stack (see
  [routing](03-routing-bgp.md)).
- A **static default route to the MX VIP** over the transit VLAN (100) for
  northbound / internet / inter-site traffic.
- MD5-authenticated OSPF adjacencies.

The Terraform [`switching`](../terraform/modules/switching) module provisions
`meraki_switch_routing_ospf` (the area-0 backbone) and a
`meraki_switch_routing_interface` per VLAN (the SVIs) on the claimed core-stack
master. Those interfaces are inert until real serials are supplied, so the plan
validates without touching hardware.

## Access-layer posture

Every access port is built to a consistent standard:

- **802.1X / MAB** for wired authentication against ISE (see
  [security](06-security.md)); a dynamic VLAN or a guest VLAN on failure.
- **Voice VLAN 20** with LLDP-MED so phones tag voice and pass data through.
- **PoE budgets** sized to the AP/camera load (the `MS130-48X` at 740 W feeds
  Wi-Fi 6E/7 APs and PoE cameras).
- **RSTP** with edge/BPDU protection on host ports; **UDLD** on fiber uplinks.
- **Sticky-MAC / port security** on static endpoints where appropriate.

## Uplink design

Access stacks uplink to the collapsed core with **2×10G LACP**, split across
two stack members so a member failure never isolates a closet. At the branches,
the primary access stack uplinks to the MX LAN at 10G (BR1/WH1) or 1G (BR2), and
secondary IDFs chain to the MDF stack. StackWise/aggregation links carry
east-west datacenter traffic to the server-leaf fabric via the MS425 tier.

Continue with [wireless](05-wireless.md).
