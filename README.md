# Enterprise Meraki Build

[![CI](https://github.com/beepingtheboops/Enterprise-Meraki-Build/actions/workflows/ci.yml/badge.svg)](https://github.com/beepingtheboops/Enterprise-Meraki-Build/actions/workflows/ci.yml)
[![Pages](https://github.com/beepingtheboops/Enterprise-Meraki-Build/actions/workflows/pages.yml/badge.svg)](https://beepingtheboops.github.io/Enterprise-Meraki-Build/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Terraform](https://img.shields.io/badge/terraform-%E2%89%A51.3-7b42bc)](https://developer.hashicorp.com/terraform)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/lint-ruff-informational)](https://github.com/astral-sh/ruff)

**A complete, enterprise-scale Cisco Meraki network — five sites, a collapsed
core, BGP, and switch stacking — described as code, validated in CI, and
provisioned with Terraform.**

This is a reference build for **Meridian Corporation**, a fictional enterprise
with a headquarters, a secondary datacenter, two branches, and a distribution
warehouse. It exercises the full Meraki stack — **MX** security appliances,
**MS / Catalyst (C9300X, MS425, MS130)** switches, **CW / MR** wireless,
**MT** environmental sensors, and **MV** cameras — the way an ideal enterprise
deployment actually fits together.

The design lives in one place: [`design/`](design/). A small Python tool
(`meraki-build`) treats that intent as the **source of truth** — it validates
the design as a CI gate, allocates all addressing with best-fit VLSM, renders
the diagrams and the hardware BOM, and emits the JSON that Terraform consumes to
build the estate against the Meraki Dashboard API. Change a host count or a VLAN
and everything downstream follows from a one-line edit.

### ▶ Live topology: https://beepingtheboops.github.io/Enterprise-Meraki-Build/

---

## The fabric at a glance

```mermaid
flowchart TB
    INET(("Internet<br/>eBGP edges"))
    subgraph FABRIC["AutoVPN fabric &bull; iBGP AS 65000"]
        HQ1["HQ1<br/>Seattle HQ + Primary DC<br/>MX450 HUB"]
        DC2["DC2<br/>Ashburn Secondary DC / DR<br/>MX250 HUB"]
    end
    INET -- eBGP --> HQ1
    INET -- eBGP --> DC2
    HQ1 <-. iBGP .-> DC2
    BR1["BR1<br/>Chicago Regional Office<br/>MX95"]
    BR1 == AutoVPN ==> HQ1
    BR1 == AutoVPN ==> DC2
    BR2["BR2<br/>Austin Branch<br/>MX85"]
    BR2 == AutoVPN ==> HQ1
    BR2 == AutoVPN ==> DC2
    WH1["WH1<br/>Reno Distribution Warehouse<br/>MX75"]
    WH1 == AutoVPN ==> HQ1
    WH1 == AutoVPN ==> DC2
    HQ1_DCF[("DC_FABRIC_HQ<br/>server-leaf fabric")]
    HQ1 -- eBGP --> HQ1_DCF
    DC2_DCF[("DC_FABRIC_DR<br/>server-leaf fabric")]
    DC2 -- eBGP --> DC2_DCF
    classDef hub fill:#0b7285,stroke:#083f4d,color:#fff;
    classDef spoke fill:#1c7ed6,stroke:#0b4884,color:#fff;
    class HQ1 hub;
    class DC2 hub;
    class BR1 spoke;
    class BR2 spoke;
    class WH1 spoke;
```

| Site | Role | Edge | LAN | Wireless |
|---|---|---|---|---|
| **HQ1** — Seattle | HQ + Primary DC | MX450 (HA), dual-ISP eBGP | **Collapsed core**: C9300X-48HX stack + MS425 DC-agg + MS130 access | CW9176/CW9166, MR57, CW9163E |
| **DC2** — Ashburn | Secondary DC / DR | MX250 (HA), dual-ISP eBGP | **Collapsed core**: C9300X-48HX + MS425 | CW9166 |
| **BR1** — Chicago | Large branch | MX95 (HA) + cellular failover | MS130 access stacks | CW9166, MR46, CW9163E |
| **BR2** — Austin | Branch | MX85 + cellular failover | MS130 stack | CW9164, MR36 |
| **WH1** — Reno | Warehouse | MX75 + cellular failover | MS130 + MS120 (dock IDF) | CW9163E, MR76, CW9164 |

**439 devices** across the estate (`make bom`): 8 appliances, 29 switches,
152 access points, 130 sensors, 120 cameras.

## Why build it this way

A network you can *review in a pull request* beats a network that lives in
someone's head and a pile of Dashboard clicks. This repo treats the design the
way you'd treat application infrastructure:

- **Intent is the source of truth.** You declare that HQ's server VLAN needs
  1,000 hosts; the allocator decides it's a `/22`. Renumbering a site is a
  one-line edit, not a migration. ([`design/`](design/))
- **Validation is a gate, not a suggestion.** `meraki-build validate` exits
  non-zero on supernet overlaps, VLANs that won't fit, SSIDs tagging a VLAN the
  site doesn't define, BGP AS mistakes, or unknown hardware — so CI blocks a bad
  design before it reaches the Dashboard. (It caught a real VLAN/SSID mismatch
  in *this* repo during development.)
- **The artifacts fall out of the design.** The subnet plan, the Mermaid
  topology, and the hardware BOM are generated, so they can't drift from intent.
- **Terraform applies the same intent.** The [`terraform/`](terraform/) root
  reads the exported JSON and provisions networks, VLANs, BGP, OSPF, switch
  stacks, SSIDs, and RF profiles with the official
  [`CiscoDevNet/meraki`](https://registry.terraform.io/providers/CiscoDevNet/meraki/latest)
  provider — no site, subnet, or peer hardcoded.

## How it fits together

```mermaid
flowchart LR
    D["design/*.yaml<br/>intent (source of truth)"] --> V["meraki-build validate<br/>CI gate"]
    D --> A["allocator<br/>best-fit VLSM"]
    A --> P["plan / bom / diagrams<br/>generated artifacts"]
    A --> J["build/design.json"]
    J --> T["terraform apply<br/>CiscoDevNet/meraki"]
    T --> M(("Meraki Dashboard<br/>5 networks"))
    V --> CI{{"CI: fail on error"}}
```

## Quickstart

```bash
git clone https://github.com/beepingtheboops/Enterprise-Meraki-Build.git
cd Enterprise-Meraki-Build
pip install -e ".[dev]"        # adds the `meraki-build` command

meraki-build validate          # gate the design (exit 1 on error)
meraki-build plan              # print the allocated subnet plan, per site
meraki-build bom               # hardware bill of materials (Markdown)
meraki-build diagram --site HQ1 --fenced   # Mermaid for one site
```

Provision it (dry run — nothing changes without your API key and an apply):

```bash
meraki-build export --out build/design.json
export TF_VAR_meraki_dashboard_api_key="..."   # org admin key
export TF_VAR_organization_id="123456"
terraform -chdir=terraform init
terraform -chdir=terraform plan
```

## What the design demonstrates

- **Collapsed core** at HQ1 and DC2 — core and distribution merged into one
  Catalyst **C9300X** physical stack (StackWise, 1 Tbps), L3 boundary on the
  switch via **OSPFv2 area 0**, default route to the MX VIP.
- **BGP** — org-wide iBGP (AS 65000) over the AutoVPN fabric; **eBGP** from each
  hub MX to two ISPs and to the in-DC server-leaf fabric, with route
  redistribution to spokes over AutoVPN. See [routing](docs/03-routing-bgp.md).
- **Switch stacking** — physical stacks (C9300X / MS130) for access and a
  flexible **MS425** stack for datacenter aggregation. See
  [switching](docs/04-switching-stacking.md).
- **SD-WAN** — dual-hub AutoVPN, application-aware steering, cellular failover
  at the branches and warehouse.
- **The full product family** — MX, MS/Catalyst, CW/MR, MT, MV — placed where
  each belongs (DC temp/leak/power sensing, warehouse ruggedized outdoor Wi-Fi,
  4K cameras with edge analytics). See [IoT & physical security](docs/07-iot-mt-mv.md).
- **Segmentation & security** — consistent VLAN plan, isolated guest/IoT/camera
  networks, 802.1X, IDS/IPS, and Umbrella SIG. See [security](docs/06-security.md).

## Repository layout

```
design/            # intent: organization.yaml + sites/*.yaml  (source of truth)
meraki_build/      # Python: loader, VLSM allocator, validator, diagram, BOM, CLI
terraform/         # CiscoDevNet/meraki IaC: modular, driven by build/design.json
docs/              # architecture, addressing, routing/BGP, switching, wireless,
                   #   security, IoT/MT/MV, hardware BOM, operations (+ diagrams/)
tests/             # pytest suite for the tooling
index.html         # self-contained interactive topology (GitHub Pages showcase)
```

## Documentation

| Doc | Covers |
|---|---|
| [01 — Architecture](docs/01-architecture.md) | Design principles, site roles, the collapsed core |
| [02 — Addressing](docs/02-addressing.md) | Supernet plan, VLSM, the org VLAN scheme |
| [03 — Routing & BGP](docs/03-routing-bgp.md) | eBGP/iBGP, AutoVPN, OSPF boundary, redistribution |
| [04 — Switching & stacking](docs/04-switching-stacking.md) | Physical vs. flexible stacks, collapsed core, L3 |
| [05 — Wireless](docs/05-wireless.md) | CW/MR mix, RF profiles, SSIDs, roaming |
| [06 — Security & segmentation](docs/06-security.md) | Firewall, IDS/IPS, 802.1X, isolation, Umbrella |
| [07 — IoT (MT) & cameras (MV)](docs/07-iot-mt-mv.md) | Sensor and camera placement and licensing |
| [08 — Hardware BOM](docs/hardware-bom.md) | Generated bill of materials |
| [09 — Operations](docs/09-operations.md) | Rollout, day-2, alerting, rollback |

## Development

```bash
pip install -e ".[dev]"
pytest -q          # tooling tests
ruff check .
make artifacts     # regenerate BOM + diagrams + design.json from the design
```

## Notes & scope

This is a **portfolio reference design**, not a production tenant. Device
serials, the organization ID, and the API key are supplied per environment; the
committed Terraform plans inertly (zero devices claimed) until real hardware is
added, so the resource shapes validate without touching a live network. Product
choices reflect current Meraki/Catalyst families; treat exact SKUs and counts as
a representative enterprise sizing rather than a quote.

## License

MIT — see [LICENSE](LICENSE).
