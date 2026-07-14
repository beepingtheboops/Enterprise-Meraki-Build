"""Roll the per-site device intent up into a bill of materials.

Counts every device by model and family across the estate, so a hardware order
and the license mix fall out of the same source of truth as the config.
"""

from __future__ import annotations

from collections import defaultdict

from .models import Design, family_of


def bom_by_model(design: Design) -> dict[str, dict]:
    """model -> {family, total, per_site: {code: count}}."""
    table: dict[str, dict] = {}
    for site in design.sites:
        for model, count, _ctx in site.device_lines():
            entry = table.setdefault(
                model,
                {"family": family_of(model) or "unknown", "total": 0, "per_site": defaultdict(int)},
            )
            entry["total"] += count
            entry["per_site"][site.code] += count
    return table


def bom_by_family(design: Design) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for entry in bom_by_model(design).values():
        totals[entry["family"]] += entry["total"]
    return dict(sorted(totals.items()))


def markdown_bom(design: Design) -> str:
    table = bom_by_model(design)
    codes = [s.code for s in design.sites]
    out = ["# Hardware Bill of Materials", "",
           "Generated from `design/` by `meraki-build bom`.", ""]
    out.append("| Family | Model | " + " | ".join(codes) + " | **Total** |")
    out.append("|---|---|" + "|".join(["---"] * len(codes)) + "|---|")
    # sort by family then model
    for model, entry in sorted(table.items(), key=lambda kv: (kv[1]["family"], kv[0])):
        row = [entry["family"], f"`{model}`"]
        row += [str(entry["per_site"].get(c, 0) or "") for c in codes]
        row.append(f"**{entry['total']}**")
        out.append("| " + " | ".join(row) + " |")
    out.append("")
    fam = bom_by_family(design)
    out.append("## Totals by family")
    out.append("")
    out.append("| Family | Devices |")
    out.append("|---|---|")
    for f, n in fam.items():
        out.append(f"| {f} | {n} |")
    out.append(f"| **all** | **{sum(fam.values())}** |")
    return "\n".join(out)
