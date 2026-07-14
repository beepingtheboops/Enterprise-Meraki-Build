from meraki_build.loader import load_design


def test_loads_design():
    d = load_design("design")
    assert d.org.name == "Meridian Corporation"
    assert d.org.bgp_as == 65000
    # 5 sites in the estate
    assert len(d.sites) == 5
    codes = {s.code for s in d.sites}
    assert codes == {"HQ1", "DC2", "BR1", "BR2", "WH1"}


def test_hubs_flagged():
    d = load_design("design")
    hubs = {s.code for s in d.sites if s.is_hub}
    assert hubs == {"HQ1", "DC2"}


def test_vlan_plan_lookup():
    d = load_design("design")
    v = d.org.vlan(35)
    assert v is not None and v.role == "guest" and v.isolated is True
