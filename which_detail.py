"""Which device detail does a ghost ID depend on?

Run after backend.py, with visits D and E from `collect.py <address> --all --vary`:
  D = the same Chromium as A and B, but another screen size
  E = the same Chromium as A and B, but another time zone
A ghost ID that disappears in D is built from the screen size; one that disappears in E, from the time zone.
One that stays in both is built from something else (graphics card, fonts, internet address...).
Writes output/which_detail.csv.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from backend import OUTPUT, ids_by_site, site_of

REAL = Path(__file__).parent / "data" / "real"
COLUMNS = ["site", "value", "where", "same_with_other_screen", "same_with_other_time_zone", "depends_on"]


def depends_on(kept_d, kept_e):
    if kept_d and kept_e:
        return "neither screen size nor time zone"
    if kept_e:
        return "screen size"
    if kept_d:
        return "time zone"
    return "screen size and time zone"


def kept(value, site, seen):
    return any(value in values for (found_site, _), values in seen.items() if found_site == site)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Which device detail does each ghost ID depend on?")
    parser.add_argument("--site", required=True, help="the chatbot's own address, as for backend.py")
    parser.add_argument("--also", action="append", default=[], help="another address the chatbot owns")
    parser.add_argument("--logs", default=str(REAL), help="folder with visit_D.har and visit_E.har")
    parser.add_argument("--output", default=str(OUTPUT), help="folder with result.csv; which_detail.csv goes here")
    parser.add_argument("--first-party", action="store_true", help="as for backend.py")
    args = parser.parse_args(argv)
    output, logs = Path(args.output), Path(args.logs)
    try:
        with (output / "result.csv").open(encoding="utf-8", newline="") as file:
            ghosts = [row for row in csv.DictReader(file) if row["verdict"] in ("ghost ID", "possible ghost ID")]
        seen = {name: ids_by_site(json.loads((logs / f"visit_{name}.har").read_text(encoding="utf-8")),
                                  {site_of(a) for a in [args.site, *args.also]}, args.first_party)
                for name in "DE"}
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read a file: {error}. Run collect.py with --all --vary and backend.py first.")
        return 1
    rows = []
    for row in ghosts:
        kept_d, kept_e = kept(row["value"], row["site"], seen["D"]), kept(row["value"], row["site"], seen["E"])
        rows.append({"site": row["site"], "value": row["value"], "where": row.get("where", "sent"),
                     "same_with_other_screen": "yes" if kept_d else "no",
                     "same_with_other_time_zone": "yes" if kept_e else "no",
                     "depends_on": depends_on(kept_d, kept_e)})
    with (output / "which_detail.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"{row['site']} {row['value'][:24]}: depends on {row['depends_on']}")
    print(f"{len(rows)} ghost IDs checked. Saved to {output / 'which_detail.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
