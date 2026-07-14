# 09 — Operations

## Rollout

The build is provisioned in a controlled order so each site converges cleanly:

1. **Validate & export.** `meraki-build validate` gates the design; `export`
   writes `build/design.json`. Nothing proceeds on a red gate.
2. **Networks & claim.** Terraform creates the five Dashboard networks and claims
   the ordered hardware into each (`meraki_network`, `meraki_network_device_claim`).
3. **Hubs first.** Provision HQ1 then DC2 — VLANs/SVIs, OSPF, eBGP to ISPs and
   the DC fabric, and the AutoVPN hub role — so the fabric core is up before any
   spoke tries to join.
4. **Spokes.** Bring up BR1, BR2, WH1 as AutoVPN spokes to both hubs; iBGP
   converges automatically and SD-WAN policy activates.
5. **Access, wireless, MT/MV.** Push switch stacks/ports, SSIDs/RF profiles, and
   claim sensors and cameras onto their isolated VLANs.
6. **Verify** against the checklist below before cutover.

## Change management

Every change is a pull request against [`design/`](../design/):

- CI runs **ruff + pytest**, then `meraki-build validate` as the gate, then
  regenerates the artifacts and **fails if the committed BOM/plan are stale**
  (so the design and its artifacts never diverge).
- A separate CI job runs `terraform fmt -check` and `terraform validate` against
  the real `CiscoDevNet/meraki` provider.
- `terraform plan` on the PR shows the exact Dashboard delta before anyone
  approves; `apply` runs from `main` after review.

This is the same discipline as application IaC: no console cowboy changes, every
diff reviewed, every apply reproducible.

## Day-2 monitoring & alerting

- **Dashboard alerts** for device down, WAN failover, high utilization,
  configuration changes, and RF issues, fanned out via webhook to the alerting
  platform.
- **MT sensor alerts** (temperature, leak, power, door) share that pipeline, so
  facilities and network events page one on-call.
- **API-driven health checks** poll the Dashboard API for licensing, firmware
  drift, and clients-per-AP, feeding the same dashboards.
- **Firmware** is staged per network with maintenance windows; hubs and spokes
  are upgraded on separate windows to protect the fabric.

## Verification checklist

| Area | Check |
|---|---|
| Fabric | AutoVPN tunnels up hub↔hub and spoke↔both-hubs; iBGP established |
| eBGP | Sessions up to both ISPs and the DC fabric; expected prefixes learned; failover on uplink down |
| OSPF | Area-0 adjacencies full on both core stacks; default route present via MX VIP |
| Stacking | Core/access stacks healthy, all members present, redundant uplinks active |
| Segmentation | Guest/IoT/camera VLANs cannot reach user/server VLANs |
| Wireless | 802.1X auth against ISE; voice roaming clean; guest splash working |
| MT/MV | Sensors reporting; cameras online with retention/analytics as designed |

## Rollback

Because state is in Terraform and intent is in git, rollback is a revert:

- **Config regression** — revert the offending PR and `terraform apply`; the
  Dashboard returns to the prior desired state.
- **Site-level** — a hub failure is absorbed by the surviving hub (DR compute at
  DC2); a branch WAN failure is absorbed by SD-WAN failover to secondary/cellular.
- **Firmware** — roll back within the Dashboard's firmware management to the
  prior stable train per network.

Back to the [README](../README.md).
