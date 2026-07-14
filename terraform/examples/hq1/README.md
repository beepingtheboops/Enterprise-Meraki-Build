# Example: bringing up HQ1 with real hardware

The root module provisions all five sites from `build/design.json`. This example
shows the extra inputs you supply per environment once hardware is on hand —
they are intentionally **not** committed to the design.

## 1. Claim serials for the collapsed-core stack

Pass the core stack serials so the SVIs and OSPF land on real switches. Create
`hq1.auto.tfvars` (git-ignored) alongside the root, or feed the module directly:

```hcl
# terraform/hq1.auto.tfvars  (example values)
core_serials = {
  HQ1 = ["Q2XX-1111-AAAA", "Q2XX-2222-BBBB"] # C9300X stack members
  DC2 = ["Q2XX-3333-CCCC", "Q2XX-4444-DDDD"]
}
```

(Extend the root `switching` module call to read `var.core_serials[each.key]`;
left empty in the committed root so the plan is inert until serials exist.)

## 2. Target just HQ1 for a first, low-blast-radius apply

```bash
export TF_VAR_meraki_dashboard_api_key="..."
export TF_VAR_organization_id="123456"
meraki-build export --out ../../build/design.json     # from repo tooling

terraform -chdir=../.. init
terraform -chdir=../.. plan  \
  -target='module.site_network["HQ1"]' \
  -target='module.appliance["HQ1"]'   \
  -target='module.switching["HQ1"]'   \
  -target='module.wireless["HQ1"]'
```

Review the plan, apply HQ1, verify against the
[operations checklist](../../../docs/09-operations.md#verification-checklist),
then drop the `-target` flags to converge the rest of the estate.

## 3. What HQ1 creates

- 1 Dashboard network (`HQ1-meridian`) with all five product types
- Collapsed-core OSPF area 0 + one SVI per VLAN on the C9300X stack
- eBGP to ISP-A, ISP-B, and the HQ server-leaf fabric; iBGP over AutoVPN
- Corp / Voice / Guest / IoT SSIDs + the `HQ-HighDensity` RF profile
