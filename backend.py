"""Which outside sites received my marker word? Reads data/sample_requests.csv, writes output/result.csv."""
import csv
from pathlib import Path
from urllib.parse import unquote, urlsplit

PROJECT_FOLDER = Path(__file__).parent
SAMPLE = PROJECT_FOLDER / "data" / "sample_requests.csv"
RESULT = PROJECT_FOLDER / "output" / "result.csv"
MARKER = "zebra7731quartz"
OWN_SITE = "mistral.ai"


def site_of(host):
    """Reduce a host like in.hotjar.com to its site, hotjar.com."""
    return ".".join(host.lower().split(".")[-2:])


def main():
    found = {}
    with SAMPLE.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            site = site_of(urlsplit(row["url"]).hostname or "")
            if not site or site == OWN_SITE:
                continue
            text = unquote(row["url"]) + " " + (row["body"] or "")
            if MARKER.lower() in text.lower():
                found.setdefault(site, set()).add(row["cookie_choice"])

    RESULT.parent.mkdir(exist_ok=True)
    with RESULT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["site", "after_accept", "after_reject"])
        for site in sorted(found):
            writer.writerow([site, "yes" if "accept" in found[site] else "no",
                             "yes" if "reject" in found[site] else "no"])
    print(f"{len(found)} outside sites received {MARKER}. Saved to output/result.csv")


if __name__ == "__main__":
    main()
