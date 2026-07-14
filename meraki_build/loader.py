"""Load and parse the design YAML into the domain model.

Parsing is deliberately strict about *shape* (required keys, types) but leaves
*policy* checks (overlaps, cross-references) to the validator, so a malformed
file fails here with a clear message and a semantically-wrong-but-valid file
fails there.
"""

from __future__ import annotations

from ipaddress import IPv4Network
from pathlib import Path

import yaml

from .models import Design, Organization, Site, VlanDef


class DesignError(ValueError):
    """Raised when the design cannot be parsed into the model."""


def _load_yaml(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except FileNotFoundError as exc:
        raise DesignError(f"missing design file: {path}") from exc
    except yaml.YAMLError as exc:
        raise DesignError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DesignError(f"{path}: top level must be a mapping")
    return data


def _require(mapping: dict, key: str, where: str):
    if key not in mapping:
        raise DesignError(f"{where}: missing required key '{key}'")
    return mapping[key]


def _net(value: str, where: str) -> IPv4Network:
    try:
        return IPv4Network(value, strict=True)
    except ValueError as exc:
        raise DesignError(f"{where}: '{value}' is not a valid network: {exc}") from exc


def _parse_org(doc: dict) -> Organization:
    o = _require(doc, "organization", "organization.yaml")
    vlan_plan = [
        VlanDef(
            id=int(_require(v, "id", "vlan_plan entry")),
            name=_require(v, "name", "vlan_plan entry"),
            role=_require(v, "role", "vlan_plan entry"),
            dhcp=v.get("dhcp", "server"),
            isolated=bool(v.get("isolated", False)),
        )
        for v in _require(o, "vlan_plan", "organization")
    ]
    return Organization(
        name=_require(o, "name", "organization"),
        supernet=_net(_require(o, "supernet", "organization"), "organization.supernet"),
        bgp_as=int(_require(o, "bgp_as", "organization")),
        timezone_default=o.get("timezone_default", "UTC"),
        conventions=o.get("conventions", {}),
        vlan_plan=vlan_plan,
        external_as={k: int(v) for k, v in o.get("external_as", {}).items()},
        sdwan=o.get("sdwan", {}),
        integrations=o.get("integrations", {}),
        licensing=o.get("licensing", {}),
    )


def _parse_site(doc: dict, path: Path) -> Site:
    s = _require(doc, "site", str(path))
    where = f"{path.name}:site"
    return Site(
        code=_require(s, "code", where),
        name=_require(s, "name", where),
        role=s.get("role", "site"),
        timezone=s.get("timezone", ""),
        supernet=_net(_require(s, "supernet", where), f"{where}.supernet"),
        is_hub=bool(s.get("is_hub", False)),
        raw=s,
    )


def load_design(design_dir: str | Path = "design") -> Design:
    """Load ``design/organization.yaml`` + ``design/sites/*.yaml`` into a Design."""
    root = Path(design_dir)
    org = _parse_org(_load_yaml(root / "organization.yaml"))

    site_files = sorted((root / "sites").glob("*.yaml"))
    if not site_files:
        raise DesignError(f"no site files found under {root / 'sites'}")

    sites = [_parse_site(_load_yaml(p), p) for p in site_files]
    return Design(org=org, sites=sites)
