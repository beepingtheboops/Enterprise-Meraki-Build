"""Command-line entry point: ``meraki-build <command>``.

Commands
    validate   Gate the design; exit 1 on any error.
    plan       Print the allocated subnet plan per site.
    bom        Print / write the hardware bill of materials (Markdown).
    diagram    Emit a Mermaid diagram (org fabric or a single site).
    export     Write build/design.json for Terraform.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .allocator import allocate_all
from .bom import markdown_bom
from .diagram import org_diagram, site_diagram
from .export import to_json
from .loader import DesignError, load_design
from .validator import summarize, validate


def _load(args) -> object:
    return load_design(args.design)


def cmd_validate(args) -> int:
    design = _load(args)
    issues = validate(design)
    for issue in issues:
        print(issue)
    errors, warnings = summarize(issues)
    if not issues:
        print(f"OK: {design.org.name} — {len(design.sites)} site(s), no issues found.")
        return 0
    print(f"\n{errors} error(s), {warnings} warning(s).")
    return 1 if errors else 0


def cmd_plan(args) -> int:
    design = allocate_all(_load(args))
    for site in design.sites:
        print(f"\n{site.code}  {site.supernet}  ({site.name})")
        print(f"  {'vlan':>4}  {'name':<12} {'subnet':<18} {'gateway':<15} {'usable':>7}")
        for a in site.allocations:
            print(f"  {a.vlan_id:>4}  {a.name:<12} {str(a.subnet):<18} "
                  f"{a.gateway:<15} {a.usable:>7}")
    return 0


def cmd_bom(args) -> int:
    design = _load(args)
    md = markdown_bom(design)
    if args.out:
        Path(args.out).write_text(md + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(md)
    return 0


def cmd_diagram(args) -> int:
    design = _load(args)
    if args.site:
        site = design.site(args.site)
        if site is None:
            print(f"no such site: {args.site}", file=sys.stderr)
            return 2
        out = site_diagram(site)
    else:
        out = org_diagram(design)
    block = f"```mermaid\n{out}\n```" if args.fenced else out
    if args.out:
        Path(args.out).write_text(block + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(block)
    return 0


def cmd_export(args) -> int:
    design = _load(args)
    js = to_json(design)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(js + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(design.sites)} sites)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="meraki-build",
        description="Validate and render an enterprise Meraki design from intent.",
    )
    p.add_argument("--design", default="design",
                   help="path to the design directory (default: design)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="gate the design; exit 1 on error").set_defaults(
        func=cmd_validate)
    sub.add_parser("plan", help="print the allocated subnet plan").set_defaults(func=cmd_plan)

    b = sub.add_parser("bom", help="hardware bill of materials")
    b.add_argument("--out", help="write Markdown to this file instead of stdout")
    b.set_defaults(func=cmd_bom)

    d = sub.add_parser("diagram", help="emit a Mermaid diagram")
    d.add_argument("--site", help="site code for a per-site diagram (omit for the org fabric)")
    d.add_argument("--out", help="write to this file instead of stdout")
    d.add_argument("--fenced", action="store_true", help="wrap output in a ```mermaid fence")
    d.set_defaults(func=cmd_diagram)

    e = sub.add_parser("export", help="write build/design.json for Terraform")
    e.add_argument("--out", default="build/design.json")
    e.set_defaults(func=cmd_export)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except DesignError as exc:
        print(f"design error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
