"""Best-fit VLSM allocation of VLAN subnets within each site's /16.

You declare a VLAN and (optionally) a host count; the allocator decides the
prefix. Requests are placed largest-first into the smallest free block that
fits, which keeps the remaining free space contiguous for growth. The result
is deterministic for a given design, so a diff of the plan is a diff of intent.
"""

from __future__ import annotations

from ipaddress import IPv4Network

from .models import Allocation, Design, Site

DEFAULT_HOSTS = 250


def _prefix_for_hosts(hosts: int) -> int:
    """Smallest IPv4 prefix length whose usable host count covers `hosts`.

    Usable = 2**(32-prefix) - 2 (network + broadcast). Never larger than /24
    of headroom below what's needed; capped at /30.
    """
    hosts = max(hosts, 1)
    prefix = 30
    while prefix > 0:
        usable = (1 << (32 - prefix)) - 2
        if usable >= hosts:
            return prefix
        prefix -= 1
    return 1


def _requested_hosts(site: Site, vlan_id: int) -> int:
    override = site.raw.get("vlan_overrides", {}).get(vlan_id, {})
    return int(override.get("hosts", DEFAULT_HOSTS))


def allocate_site(site: Site, design: Design) -> list[Allocation]:
    """Allocate every VLAN the site declares. Raises if it will not fit."""
    supernet = site.supernet
    # Build (vlan_id, prefix) requests, largest block (smallest prefix) first.
    requests: list[tuple[int, int]] = []
    for vlan_id in site.vlans:
        vdef = design.org.vlan(vlan_id)
        if vdef is None:
            raise ValueError(f"{site.code}: VLAN {vlan_id} not in org vlan_plan")
        if vdef.role == "routing":
            prefix = 29          # transit / p2p: a /29 is plenty
        else:
            prefix = _prefix_for_hosts(_requested_hosts(site, vlan_id))
        requests.append((vlan_id, prefix))
    requests.sort(key=lambda r: r[1])          # smallest prefix (biggest net) first

    # Track free blocks; start with the whole supernet.
    free: list[IPv4Network] = [supernet]
    allocations: list[Allocation] = []

    for vlan_id, prefix in requests:
        block = _carve(free, prefix)
        if block is None:
            raise ValueError(
                f"{site.code}: cannot fit VLAN {vlan_id} (/{prefix}) in {supernet}"
            )
        vdef = design.org.vlan(vlan_id)
        gateway = str(next(block.hosts()))
        allocations.append(
            Allocation(
                vlan_id=vlan_id,
                name=vdef.name,
                subnet=block,
                gateway=gateway,
                usable=block.num_addresses - 2 if block.prefixlen <= 30 else block.num_addresses,
                hosts_requested=_requested_hosts(site, vlan_id)
                if vdef.role != "routing" else 0,
            )
        )
    allocations.sort(key=lambda a: a.vlan_id)
    return allocations


def _carve(free: list[IPv4Network], prefix: int) -> IPv4Network | None:
    """Best-fit: pick the smallest free block that can hold a /prefix, split it,
    return the allocated block and return the remainder to the free list."""
    candidates = [b for b in free if b.prefixlen <= prefix]
    if not candidates:
        return None
    # Best fit: the smallest free block (highest prefixlen) that still fits,
    # tie-broken by lowest address for stable, readable allocation.
    best = min(candidates, key=lambda b: (-b.prefixlen, int(b.network_address)))
    free.remove(best)
    if best.prefixlen == prefix:
        return best
    # Split `best` down toward `prefix`, allocating the first sub-block and
    # returning the siblings to the free pool.
    current = best
    while current.prefixlen < prefix:
        left, right = list(current.subnets(prefixlen_diff=1))
        free.append(right)
        current = left
    free.sort(key=lambda b: int(b.network_address))
    return current


def allocate_all(design: Design) -> Design:
    """Populate ``site.allocations`` for every site. Returns the same Design."""
    for site in design.sites:
        site.allocations = allocate_site(site, design)
    return design
