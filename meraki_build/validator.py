"""Validate the design as a *gate*.

``meraki-build validate`` exits non-zero on any error, so CI blocks a design
change that would break the build before it ever reaches the Dashboard. Errors
are hard stops (overlaps, dangling references, impossible addressing);
warnings flag things worth a human's eye (odd host counts, missing HA on a hub).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from ipaddress import IPv4Network

from .allocator import allocate_site
from .models import Design, family_of


@dataclass
class Issue:
    level: str      # "error" | "warning"
    site: str
    message: str

    def __str__(self) -> str:
        tag = "ERROR " if self.level == "error" else "WARN  "
        loc = f"[{self.site}] " if self.site else ""
        return f"{tag} {loc}{self.message}"


def validate(design: Design) -> list[Issue]:
    issues: list[Issue] = []
    org = design.org
    code_re = re.compile(org.conventions.get("site_code_pattern", ".*"))

    # --- org-level -----------------------------------------------------------
    seen_codes: set[str] = set()
    for site in design.sites:
        if site.code in seen_codes:
            issues.append(Issue("error", site.code, "duplicate site code"))
        seen_codes.add(site.code)
        if not code_re.match(site.code):
            issues.append(Issue("error", site.code,
                                f"site code does not match convention {code_re.pattern!r}"))

    # --- supernet containment + overlap -------------------------------------
    _check_supernets(design, issues)

    # --- SD-WAN hub sanity ---------------------------------------------------
    declared_hubs = {s.code for s in design.sites if s.is_hub}
    plan_hubs = set(org.sdwan.get("hubs", []))
    if declared_hubs != plan_hubs:
        issues.append(Issue("error", "",
            f"AutoVPN hubs mismatch: sites flag {sorted(declared_hubs)} "
            f"but org.sdwan.hubs = {sorted(plan_hubs)}"))
    if not declared_hubs:
        issues.append(Issue("error", "", "no AutoVPN hub defined; spokes cannot converge"))

    # --- per-site checks -----------------------------------------------------
    for site in design.sites:
        _check_site(site, design, issues)

    return issues


def _check_supernets(design: Design, issues: list[Issue]) -> None:
    org_net = design.org.supernet
    nets: list[tuple[str, IPv4Network]] = []
    for site in design.sites:
        if not site.supernet.subnet_of(org_net):
            issues.append(Issue("error", site.code,
                f"supernet {site.supernet} is not within org supernet {org_net}"))
        for code, other in nets:
            if site.supernet.overlaps(other):
                issues.append(Issue("error", site.code,
                    f"supernet {site.supernet} overlaps {code} {other}"))
        nets.append((site.code, site.supernet))


def _check_site(site, design, issues: list[Issue]) -> None:
    org = design.org
    code = site.code

    # VLAN references must exist in the org plan.
    for vlan_id in site.vlans:
        if org.vlan(vlan_id) is None:
            issues.append(Issue("error", code, f"VLAN {vlan_id} not defined in org vlan_plan"))

    # Addressing must actually fit; run the allocator and surface failures.
    try:
        allocate_site(site, design)
    except ValueError as exc:
        issues.append(Issue("error", code, str(exc)))

    # Device models must belong to a known family.
    for model, _count, ctx in site.device_lines():
        if family_of(model) is None:
            issues.append(Issue("error", code, f"unrecognized device model '{model}' ({ctx})"))

    # SSIDs must map to a VLAN the site instantiates.
    for ssid in site.raw.get("wireless", {}).get("ssids", []):
        v = ssid.get("vlan")
        if v is not None and v not in site.vlans:
            issues.append(Issue("error", code,
                f"SSID '{ssid.get('name')}' tags VLAN {v} which the site does not define"))

    # BGP: every eBGP neighbor's remote_as must resolve; hubs peer eBGP, spokes don't.
    bgp = site.bgp
    if bgp.get("enabled"):
        if int(bgp.get("as", 0)) != org.bgp_as:
            issues.append(Issue("error", code,
                f"BGP AS {bgp.get('as')} != org AS {org.bgp_as} "
                "(iBGP fabric must share the org AS)"))
        for nb in bgp.get("neighbors", []):
            ras = nb.get("remote_as")
            if isinstance(ras, str) and ras not in org.external_as:
                issues.append(Issue("error", code,
                    f"BGP neighbor {nb.get('ip')} references unknown external AS '{ras}'"))
        if not site.is_hub and bgp.get("neighbors"):
            issues.append(Issue("warning", code,
                "spoke declares eBGP neighbors; spokes normally learn routes "
                "via iBGP over AutoVPN only"))
        if site.is_hub and not bgp.get("neighbors"):
            issues.append(Issue("warning", code, "hub has BGP enabled but no eBGP neighbors"))

    # Guest/IoT VLANs should be isolated.
    for vlan_id in site.vlans:
        vdef = org.vlan(vlan_id)
        if vdef and vdef.role in ("guest", "iot", "physsec") and not vdef.isolated:
            issues.append(Issue("warning", code,
                f"VLAN {vlan_id} ({vdef.name}, role {vdef.role}) is not marked isolated"))

    # A hub without HA on its appliance is a resilience risk worth flagging.
    if site.is_hub and not site.appliance.get("ha"):
        issues.append(Issue("warning", code,
            "AutoVPN hub appliance has no HA (warm spare) configured"))


def summarize(issues: list[Issue]) -> tuple[int, int]:
    errors = sum(1 for i in issues if i.level == "error")
    warnings = sum(1 for i in issues if i.level == "warning")
    return errors, warnings
