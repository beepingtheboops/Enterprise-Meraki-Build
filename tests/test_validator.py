from meraki_build.loader import load_design
from meraki_build.validator import summarize, validate


def test_shipped_design_has_no_errors():
    d = load_design("design")
    issues = validate(d)
    errors, _warnings = summarize(issues)
    assert errors == 0, "\n".join(str(i) for i in issues)


def test_detects_overlapping_supernets():
    d = load_design("design")
    d.sites[1].supernet = d.sites[0].supernet   # force an overlap
    issues = validate(d)
    assert any("overlaps" in i.message for i in issues if i.level == "error")


def test_detects_unknown_vlan_reference():
    d = load_design("design")
    d.sites[0].raw["vlans"].append(4094)        # not in org vlan_plan
    issues = validate(d)
    assert any("4094" in i.message for i in issues if i.level == "error")


def test_detects_bad_bgp_as():
    d = load_design("design")
    d.site("HQ1").raw["appliance"]["bgp"]["as"] = 65001
    issues = validate(d)
    assert any("BGP AS" in i.message for i in issues if i.level == "error")


def test_detects_unknown_device_model():
    d = load_design("design")
    d.site("BR2").raw["wireless"]["aps"].append({"model": "ZZ999", "count": 1})
    issues = validate(d)
    assert any("ZZ999" in i.message for i in issues if i.level == "error")


def test_ssid_vlan_must_exist():
    d = load_design("design")
    d.site("BR2").raw["wireless"]["ssids"].append(
        {"number": 9, "name": "Bad", "vlan": 40}  # BR2 has no VLAN 40 (servers)
    )
    issues = validate(d)
    assert any("does not define" in i.message for i in issues if i.level == "error")
