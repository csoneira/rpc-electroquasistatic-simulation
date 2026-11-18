#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json

from mrpc_sim.registry import ProjectRegistry


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect project material/detector/case registries.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List registry IDs")
    p_list.add_argument("kind", choices=["materials", "detectors", "cases"])

    p_show = sub.add_parser("show", help="Show one resolved registry entry")
    p_show.add_argument("kind", choices=["material", "detector", "case"])
    p_show.add_argument("id")
    p_show.add_argument("--allow-incomplete", action="store_true")

    p_expand = sub.add_parser("expand-case", help="Expand a case into concrete run points")
    p_expand.add_argument("case_id")
    p_expand.add_argument("--allow-incomplete", action="store_true")

    args = parser.parse_args()
    reg = ProjectRegistry()

    if args.command == "list":
        table = getattr(reg, args.kind)
        for key in sorted(table):
            entry = table[key]
            status = f" [{entry.get('status')}]" if args.kind == "detectors" else ""
            print(f"{key}{status}: {entry.get('display_name', '')}")
        return

    if args.command == "show":
        if args.kind == "material":
            obj = reg.material(args.id)
        elif args.kind == "detector":
            obj = reg.detector(args.id, require_complete=not args.allow_incomplete)
        else:
            obj = reg.case(args.id)
        print(json.dumps(obj, indent=2, sort_keys=True))
        return

    points = reg.expand_case(
        args.case_id,
        require_complete=not args.allow_incomplete,
    )
    serializable = [
        {
            "case_id": p["case_id"],
            "detector_id": p["detector_id"],
            "point_index": p["point_index"],
            "parameters": p["parameters"],
            "source_model": p["source_model"],
            "solver": p["solver"],
        }
        for p in points
    ]
    print(json.dumps(serializable, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
