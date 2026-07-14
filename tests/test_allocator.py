
from meraki_build.allocator import _prefix_for_hosts, allocate_all
from meraki_build.loader import load_design


def test_prefix_for_hosts():
    assert _prefix_for_hosts(1) == 30
    assert _prefix_for_hosts(30) == 27      # 30 usable -> /27 (30 hosts)
    assert _prefix_for_hosts(250) == 24     # 254 usable
    assert _prefix_for_hosts(500) == 23     # 510 usable
    assert _prefix_for_hosts(1000) == 22    # 1022 usable
    assert _prefix_for_hosts(1500) == 21    # 2046 usable


def test_allocations_are_within_site_and_disjoint():
    d = allocate_all(load_design("design"))
    for site in d.sites:
        nets = [a.subnet for a in site.allocations]
        # every allocation sits inside the site supernet
        for n in nets:
            assert n.subnet_of(site.supernet), f"{n} not in {site.supernet}"
        # pairwise disjoint
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                assert not nets[i].overlaps(nets[j]), f"{nets[i]} overlaps {nets[j]}"


def test_large_vlan_gets_large_block():
    d = allocate_all(load_design("design"))
    hq = d.site("HQ1")
    servers = next(a for a in hq.allocations if a.vlan_id == 40)  # 1000 hosts
    assert servers.subnet.prefixlen <= 22


def test_deterministic():
    a = allocate_all(load_design("design"))
    b = allocate_all(load_design("design"))
    for sa, sb in zip(a.sites, b.sites, strict=True):
        assert [str(x.subnet) for x in sa.allocations] == [str(x.subnet) for x in sb.allocations]
