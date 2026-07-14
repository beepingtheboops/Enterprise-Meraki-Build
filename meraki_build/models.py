"""Typed, dependency-light domain model for the network design.

Plain dataclasses — no ORM, no framework. The loader builds these from YAML and
every other module (validator, allocator, diagram, bom) reasons about *these*
objects rather than raw dicts, so a schema change is caught in one place.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from ipaddress import IPv4Network

# --- Product-family recognition ----------------------------------------------
# Prefix -> family. Used by the validator (reject unknown models) and the BOM.
PRODUCT_FAMILIES: dict[str, str] = {
    "MX": "appliance",
    "MS": "switch",
    "C9300": "switch",       # Catalyst managed by Meraki (C9300 / C9300X / C9300L)
    "C9500": "switch",
    "CW": "wireless",        # Catalyst Wireless (Wi-Fi 6E/7)
    "MR": "wireless",        # Meraki wireless
    "MT": "sensor",
    "MV": "camera",
}


def family_of(model: str) -> str | None:
    """Return the product family for a model string, or None if unrecognized."""
    m = model.upper()
    # Longest prefixes first so 'C9300' wins over a hypothetical 'C9'.
    for prefix in sorted(PRODUCT_FAMILIES, key=len, reverse=True):
        if m.startswith(prefix):
            return PRODUCT_FAMILIES[prefix]
    return None


@dataclass
class VlanDef:
    id: int
    name: str
    role: str
    dhcp: str = "server"
    isolated: bool = False


@dataclass
class Allocation:
    """A concrete subnet handed to one VLAN at one site (filled by the allocator)."""
    vlan_id: int
    name: str
    subnet: IPv4Network
    gateway: str
    usable: int
    hosts_requested: int


@dataclass
class Site:
    code: str
    name: str
    role: str
    timezone: str
    supernet: IPv4Network
    is_hub: bool
    raw: dict = field(default_factory=dict)          # full parsed YAML for this site
    allocations: list[Allocation] = field(default_factory=list)

    # --- convenience accessors over the raw intent ---------------------------
    @property
    def appliance(self) -> dict:
        return self.raw.get("appliance", {})

    @property
    def vlans(self) -> list[int]:
        return self.raw.get("vlans", [])

    @property
    def bgp(self) -> dict:
        return self.appliance.get("bgp", {})

    def device_lines(self) -> list[tuple[str, int, str]]:
        """Flatten every device the site declares into (model, count, context)."""
        out: list[tuple[str, int, str]] = []
        app = self.appliance
        if app.get("model"):
            out.append((app["model"], 2 if app.get("ha") else 1, "appliance"))
        for grp in ("core", "dc_aggregation"):
            block = self.raw.get(grp, {})
            st = block.get("stack")
            if st:
                out.append((st["model"], st.get("members", 1), grp))
        for acc in self.raw.get("access", []):
            out.append((acc["model"], acc.get("members", 1), f"access:{acc.get('idf','')}"))
        for ap in self.raw.get("wireless", {}).get("aps", []):
            out.append((ap["model"], ap.get("count", 1), "wireless"))
        for s in self.raw.get("sensors", []):
            out.append((s["model"], s.get("count", 1), "sensor"))
        for c in self.raw.get("cameras", []):
            out.append((c["model"], c.get("count", 1), "camera"))
        return out


@dataclass
class Organization:
    name: str
    supernet: IPv4Network
    bgp_as: int
    timezone_default: str
    conventions: dict
    vlan_plan: list[VlanDef]
    external_as: dict[str, int]
    sdwan: dict
    integrations: dict
    licensing: dict

    def vlan(self, vlan_id: int) -> VlanDef | None:
        return next((v for v in self.vlan_plan if v.id == vlan_id), None)


@dataclass
class Design:
    org: Organization
    sites: list[Site]

    def site(self, code: str) -> Site | None:
        return next((s for s in self.sites if s.code == code), None)
