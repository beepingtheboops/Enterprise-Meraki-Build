"""Render Mermaid diagrams straight from the design intent.

Two views:
  * ``org``  — the WAN / SD-WAN fabric: dual AutoVPN hubs, spokes, eBGP edges.
  * ``site`` — one site's layers (edge -> core -> access -> endpoints).

Emitting diagrams-as-code from the same source of truth means the picture can
never drift from the config the way a hand-drawn Visio does.
"""

from __future__ import annotations

from .models import Design, Site


def _label(*parts: object) -> str:
    """Join non-empty label parts with a Mermaid line break."""
    return "<br/>".join(str(p) for p in parts if p not in (None, ""))


def org_diagram(design: Design) -> str:
    org = design.org
    hubs = [s for s in design.sites if s.is_hub]
    spokes = [s for s in design.sites if not s.is_hub]

    lines = ["flowchart TB", '    INET(("Internet<br/>eBGP edges"))']
    lines.append(f'    subgraph FABRIC["AutoVPN fabric &bull; iBGP AS {org.bgp_as}"]')
    for h in hubs:
        lbl = _label(h.code, h.name, f'{h.appliance.get("model", "")} HUB')
        lines.append(f'        {h.code}["{lbl}"]')
    lines.append("    end")

    for h in hubs:
        if any(str(nb.get("remote_as", "")).startswith("ISP") for nb in h.bgp.get("neighbors", [])):
            lines.append(f"    INET -- eBGP --> {h.code}")

    for i in range(len(hubs)):
        for j in range(i + 1, len(hubs)):
            lines.append(f"    {hubs[i].code} <-. iBGP .-> {hubs[j].code}")

    for sp in spokes:
        lbl = _label(sp.code, sp.name, sp.appliance.get("model", ""))
        lines.append(f'    {sp.code}["{lbl}"]')
        for h in hubs:
            lines.append(f"    {sp.code} == AutoVPN ==> {h.code}")

    for h in hubs:
        for nb in h.bgp.get("neighbors", []):
            ras = str(nb.get("remote_as", ""))
            if ras.startswith("DC_FABRIC"):
                fid = f"{h.code}_DCF"
                lines.append(f'    {fid}[("{ras}<br/>server-leaf fabric")]')
                lines.append(f"    {h.code} -- eBGP --> {fid}")

    lines.append("    classDef hub fill:#0b7285,stroke:#083f4d,color:#fff;")
    lines.append("    classDef spoke fill:#1c7ed6,stroke:#0b4884,color:#fff;")
    lines += [f"    class {h.code} hub;" for h in hubs]
    lines += [f"    class {sp.code} spoke;" for sp in spokes]
    return "\n".join(lines)


def site_diagram(site: Site) -> str:
    app = site.appliance
    ha = " (HA)" if app.get("ha") else ""
    lines = ["flowchart TB", '    WAN(("WAN / SD-WAN"))']
    mx_label = _label(f"{site.code}-EDGE", f"{app.get('model', 'MX')}{ha}")
    lines.append(f'    MX["{mx_label}"]')
    lines.append("    WAN --> MX")

    core = site.raw.get("core", {})
    if core:
        st = core.get("stack", {})
        lbl = _label(st.get("name", "CORE"),
                     f'{st.get("model", "")} x{st.get("members", 1)}',
                     "collapsed core &bull; OSPF a0")
        lines.append(f'    CORE["{lbl}"]')
        lines.append("    MX == 10G LACP ==> CORE")
        parent = "CORE"
    else:
        lines.append("    %% branch: MX is the L3 gateway")
        parent = "MX"

    dcagg = site.raw.get("dc_aggregation", {})
    if dcagg:
        st = dcagg.get("stack", {})
        lbl = _label(st.get("name", "DCAGG"),
                     f'{st.get("model", "")} x{st.get("members", 1)}', "DC aggregation")
        lines.append(f'    DCAGG["{lbl}"]')
        lines.append("    CORE --> DCAGG")

    for acc in site.raw.get("access", []):
        aid = acc["stack"].replace("-", "_")
        lbl = _label(acc["stack"], f'{acc["model"]} x{acc.get("members", 1)}', acc.get("idf", ""))
        lines.append(f'    {aid}["{lbl}"]')
        lines.append(f"    {parent} --> {aid}")

    w = site.raw.get("wireless", {})
    if w.get("aps"):
        n = sum(a.get("count", 0) for a in w["aps"])
        lines.append(f'    AP(["Wireless: {n} AP (CW/MR)"])')
        lines.append(f"    {parent} -.-> AP")
    if site.raw.get("sensors"):
        n = sum(s.get("count", 0) for s in site.raw["sensors"])
        lines.append(f'    MT(["MT sensors x{n}"])')
        lines.append(f"    {parent} -.-> MT")
    if site.raw.get("cameras"):
        n = sum(c.get("count", 0) for c in site.raw["cameras"])
        lines.append(f'    MV(["MV cameras x{n}"])')
        lines.append(f"    {parent} -.-> MV")

    lines.append("    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;")
    lines.append("    class MX edge;")
    return "\n".join(lines)
