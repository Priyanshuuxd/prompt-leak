"""Save one run as data/runs/<name>.json for the page: which windows (A to E) each ID was seen in.

Run after backend.py (and with visits D and E from `collect.py --all --vary`):
  uv run python snapshot.py --name ChatGPT --site chatgpt.com --logs <logs> --output <out>
Every value is cut to its first 4 characters, so no cookie or token is stored in the repository.
"""
import argparse
import csv
import datetime
import json
import sys
from pathlib import Path

from backend import details_by_site, ids_by_site, read_device, site_of

RUNS = Path(__file__).parent / "data" / "runs"
WINDOWS = "ABCDE"
MAX_ONE_TIME = 400  # enough to draw; the full count is kept in "counts"


def short(value):
    return f"{value[:4]}… ({len(value)})"


def pattern(seen):
    return "".join(name if name in seen else "-" for name in WINDOWS)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Save one run for the page.")
    parser.add_argument("--name", required=True, help="the chatbot's name on the page, like ChatGPT")
    parser.add_argument("--site", required=True, help="the chatbot's own address, as for backend.py")
    parser.add_argument("--also", action="append", default=[], help="another address the chatbot owns")
    parser.add_argument("--logs", required=True, help="folder with visit_A.har to visit_E.har")
    parser.add_argument("--output", required=True, help="folder with result.csv and about.json")
    parser.add_argument("--first-party", action="store_true", help="as for backend.py")
    parser.add_argument("--runs", default=str(RUNS), help="where to save <name>.json")
    args = parser.parse_args(argv)
    logs, output = Path(args.logs), Path(args.output)
    own = {site_of(a) for a in [args.site, *args.also]}
    try:
        with (output / "result.csv").open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        about = json.loads((output / "about.json").read_text(encoding="utf-8"))
        hars = {name: json.loads((logs / f"visit_{name}.har").read_text(encoding="utf-8"))
                for name in WINDOWS if (logs / f"visit_{name}.har").exists()}
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read a file: {error}. Run collect.py and backend.py first.")
        return 1

    seen = {name: ids_by_site(har, own, args.first_party) for name, har in hars.items()}
    details = {name: details_by_site(har, read_device(logs / f"visit_{name}.har")) for name, har in hars.items()}
    ids, details_out, counts = [], [], {}
    for row in rows:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
        if row["verdict"] == "device details sent":
            windows = {name for name in hars if row["value"] in details[name].get(row["site"], set())}
            details_out.append({"site": row["site"], "label": row["value"], "pattern": pattern(windows)})
            continue
        if row["verdict"] == "one-time ID" and counts["one-time ID"] > MAX_ONE_TIME:
            continue
        windows = {name for name in hars
                   if any(row["value"] in values for (site, _), values in seen[name].items() if site == row["site"])}
        windows |= {name for name in "ABC" if row[f"in_{name}"] == "yes"}
        ids.append({"site": row["site"], "owner": "chatbot" if row["site"] in own else "outside",
                    "where": row["where"], "verdict": row["verdict"], "pattern": pattern(windows),
                    "value": short(row["value"])})

    snapshot = {
        "name": args.name, "chatbot": args.site, "date": datetime.date.today().isoformat(),
        "windows": {"A": "Chrome", "B": "Chrome again", "C": "Firefox", "D": "other screen", "E": "New York time"},
        "requests": {name: len(har.get("log", {}).get("entries", [])) for name, har in hars.items()},
        "first_party": args.first_party, "counts": counts,
        "outside_sites": sorted({row["site"] for row in rows if row["site"] not in own}),
        "ids": ids, "details": details_out, "ghost_sites": about.get("ghost_sites", []),
    }
    runs = Path(args.runs)
    runs.mkdir(parents=True, exist_ok=True)
    path = runs / f"{args.name.lower().replace(' ', '_')}.json"
    path.write_text(json.dumps(snapshot, indent=1), encoding="utf-8")
    print(f"{args.name}: {counts.get('ghost ID', 0)} ghost IDs, {counts.get('possible ghost ID', 0)} possible, "
          f"{counts.get('setting', 0)} the same everywhere, {counts.get('one-time ID', 0)} one-time. Saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
