import argparse
import csv
import json
import os
import sys
from pathlib import Path

from . import demo
from .http import ApiError, request
from .plan import STEPS, live_uses, make_plan

BASE = "https://api.hubapi.com"


def download(token: str, folder: Path, base: str = BASE) -> int:
    """Save every workflow as JSON. Read-only, and the files double as a backup."""
    headers = {"Authorization": f"Bearer {token}"}
    folder.mkdir(parents=True, exist_ok=True)
    url, count = f"{base}/automation/v4/flows?limit=100", 0
    while url:
        page = request("GET", url, headers)
        for item in page["results"]:
            flow = request("GET", f"{base}/automation/v4/flows/{item['id']}", headers)
            (folder / f"{item['id']}.json").write_text(json.dumps(flow, indent=2))
            count += 1
        after = page.get("paging", {}).get("next", {}).get("after")
        url = f"{base}/automation/v4/flows?limit=100&after={after}" if after else None
    return count


def read_folder(folder: str) -> list[dict]:
    files = sorted(Path(folder).glob("*.json"))
    if not files:
        sys.exit(f"No workflow files in {folder}. Run 'fieldmove download' first.")
    return [json.loads(f.read_text()) for f in files]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fieldmove", description="Plan a HubSpot field move.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="plan a move across 120 made-up workflows")
    d = sub.add_parser("download", help="read-only: save every workflow as JSON")
    d.add_argument("--folder", default="out/before")
    p = sub.add_parser("plan", help="list every use and the order to change them")
    p.add_argument("field", help="internal name of the field")
    p.add_argument("--folder", default="out/before")
    p.add_argument("--out", default="out/plan.csv")
    c = sub.add_parser("check", help="fail if a live workflow still uses the old field")
    c.add_argument("field")
    c.add_argument("--folder", default="out/after")
    args = parser.parse_args(argv)

    if args.command == "demo":
        demo.run()
    elif args.command == "download":
        token = os.environ.get("HUBSPOT_TOKEN", "").strip()
        if not token:
            sys.exit("Set HUBSPOT_TOKEN first. See .env.example.")
        try:
            print(f"Saved {download(token, Path(args.folder))} workflows to {args.folder}.")
        except ApiError as err:
            sys.exit(f"Stopped: {err}")
    elif args.command == "plan":
        flows = read_folder(args.folder)
        plan = make_plan(flows, args.field)
        demo.print_plan(plan, len(flows))
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Step", "What to do", "Workflow ID", "Workflow", "Uses", "Where"])
            for i in plan:
                kinds = ", ".join(sorted({u.kind for u in i.uses}))
                where = "; ".join(u.where for u in i.uses)
                writer.writerow([i.step, STEPS[i.step], i.flow_id, i.name, kinds, where])
        print(f"\nSaved {out}.")
    else:
        left = live_uses(read_folder(args.folder), args.field)
        for flow in left:
            print(f"Still uses {args.field}: {flow['id']} {flow.get('name')}")
        if left:
            sys.exit(1)
        print(
            f"No live workflow uses {args.field}. Check lists, forms and reports before deleting it."
        )


if __name__ == "__main__":
    main()
