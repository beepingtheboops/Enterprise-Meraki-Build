"""Export the validated, allocated design to a JSON Terraform consumes.

The Terraform root reads ``build/design.json`` with ``jsondecode(file(...))`` and
iterates it with ``for_each``. Keeping the intent in YAML for humans and emitting
JSON for Terraform means one source of truth drives both the docs and the apply.
"""

from __future__ import annotations

import json

from .allocator import allocate_all
from .models import Design


def to_dict(design: Design) -> dict:
    allocate_all(design)
    org = design.org
    out = {
        "organization": {
            "name": org.name,
            "supernet": str(org.supernet),
            "bgp_as": org.bgp_as,
            "timezone_default": org.timezone_default,
            "external_as": org.external_as,
            "sdwan": org.sdwan,
        },
        "vlan_plan": [
            {"id": v.id, "name": v.name, "role": v.role, "dhcp": v.dhcp, "isolated": v.isolated}
            for v in org.vlan_plan
        ],
        "sites": {},
    }
    for site in design.sites:
        out["sites"][site.code] = {
            "code": site.code,
            "name": site.name,
            "role": site.role,
            "timezone": site.timezone or org.timezone_default,
            "supernet": str(site.supernet),
            "is_hub": site.is_hub,
            "appliance": site.appliance,
            "vlans": [
                {
                    "id": a.vlan_id,
                    "name": a.name,
                    "subnet": str(a.subnet),
                    "gateway": a.gateway,
                    "usable": a.usable,
                }
                for a in site.allocations
            ],
            "wireless": site.raw.get("wireless", {}),
            "core": site.raw.get("core", {}),
            "access": site.raw.get("access", []),
        }
    return out


def to_json(design: Design, indent: int = 2) -> str:
    return json.dumps(to_dict(design), indent=indent, default=str)
