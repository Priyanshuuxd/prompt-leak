"""Ghost ID detector: which outside companies recognise my device after I clear everything?

Reads three network logs (HAR files):
  A = fresh private window on my computer
  B = another fresh private window, same computer
  C = a different browser engine (Firefox) on the same laptop, or a different computer
and, if present, which scripts used fingerprinting features in each visit (visit_X_apis.json).
Writes output/result.csv and output/about.json.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

PROJECT_FOLDER = Path(__file__).parent
DATA = PROJECT_FOLDER / "data"
OUTPUT = PROJECT_FOLDER / "output"
SAMPLE_SITE = "chat.example"
COLUMNS = ["site", "company", "category", "value", "in_A", "in_B", "in_C", "fingerprint_features", "verdict"]
MIN_LENGTH = 8  # shorter values match by chance too often
FINGERPRINTER = 3  # a company whose scripts use this many fingerprinting features
SKIP_HEADERS = {"user-agent", "accept", "accept-language", "accept-encoding", "host",
                "content-type", "content-length", "origin", "connection"}
TOKEN = re.compile(r"[A-Za-z0-9_\-]+")
# Bot-check companies: their codes show up only when a visit is challenged, which is not tracking.
ROBOT_CHECK_SITES = {"cloudflare.com", "hcaptcha.com", "arkoselabs.com"}


def site_of(host):
    """Reduce a host like fp.adnet-example.test to its site, adnet-example.test."""
    parts = host.lower().rstrip(".").split(".")
    if len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "ac", "gov", "net"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def looks_like_an_id(token):
    """Long, and a mix of letters and digits: plain words and plain numbers are left out."""
    letters = sum(ch.isalpha() for ch in token)
    digits = sum(ch.isdigit() for ch in token)
    return len(token) >= MIN_LENGTH and letters >= 2 and digits >= 1


def texts_of(request):
    """Every part of a request that can carry an ID: address, headers, body."""
    url = request.get("url", "")
    parts = urlsplit(url)
    yield unquote(parts.query)
    yield unquote(parts.path)
    for header in request.get("headers", []):
        if header.get("name", "").lower() not in SKIP_HEADERS:
            yield unquote(header.get("value") or "")
    post = request.get("postData") or {}
    yield post.get("text") or ""
    for param in post.get("params") or []:
        yield param.get("value") or ""


def ids_by_site(har, own_sites):
    """{site: set of ID-like values} for every outside site in one log."""
    found = {}
    for item in har.get("log", {}).get("entries", []):
        request = item.get("request", {})
        host = urlsplit(request.get("url", "")).hostname
        if not host or site_of(host) in own_sites or site_of(host) in ROBOT_CHECK_SITES:
            continue
        values = found.setdefault(site_of(host), set())
        for text in texts_of(request):
            values.update(token for token in TOKEN.findall(text) if looks_like_an_id(token))
    return found


def verdict(in_a, in_b, in_c, features):
    if in_a and in_b and not in_c:
        return "ghost ID"
    if in_a and in_b and in_c:
        # The same in two browser engines. Usually a setting, unless the company fingerprints.
        return "possible ghost ID" if features >= FINGERPRINTER else "setting"
    return "one-time ID"


def features_by_site(api_logs):
    """{site: set of fingerprinting features its scripts used} over all visits."""
    found = {}
    for calls in api_logs:
        for call in calls:
            host = urlsplit(call.get("script", "")).hostname
            if host:
                found.setdefault(site_of(host), set()).add(call.get("api", ""))
    return found


def read_api_log(har_path):
    """visit_A.har -> visit_A_apis.json beside it; an empty list if there is none."""
    path = Path(har_path).with_name(Path(har_path).stem + "_apis.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def find_tracker(site, trackers):
    for tracker in trackers:
        known = tracker["domain"].strip().lower()
        if site == known or site.endswith("." + known):
            return tracker
    return None


def compare(logs, own_sites, trackers, api_logs=()):
    seen = {name: ids_by_site(har, own_sites) for name, har in logs.items()}
    features = features_by_site(api_logs)
    pairs = {(site, value) for found in seen.values() for site, values in found.items() for value in values}
    rows = []
    for site, value in sorted(pairs):
        flags = {name: value in seen[name].get(site, set()) for name in "ABC"}
        tracker = find_tracker(site, trackers)
        used = len(features.get(site, set()))
        rows.append({
            "site": site,
            "company": tracker["company"] if tracker else "Unknown",
            "category": tracker["category"] if tracker else "unknown",
            "value": value,
            "in_A": "yes" if flags["A"] else "no",
            "in_B": "yes" if flags["B"] else "no",
            "in_C": "yes" if flags["C"] else "no",
            "fingerprint_features": used,
            "verdict": verdict(flags["A"], flags["B"], flags["C"], used),
        })
    order = {"ghost ID": 0, "possible ghost ID": 1, "one-time ID": 2, "setting": 3}
    return sorted(rows, key=lambda row: (order[row["verdict"]], row["site"], row["value"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Which outside companies recognise my device?")
    parser.add_argument("--site", default=SAMPLE_SITE, help="the chatbot's own address, not counted")
    parser.add_argument("--also", action="append", default=[], help="another address the chatbot owns")
    parser.add_argument("--a", default=str(DATA / "visit_A.har"), help="log of visit A")
    parser.add_argument("--b", default=str(DATA / "visit_B.har"), help="log of visit B")
    parser.add_argument("--c", default=str(DATA / "visit_C.har"), help="log of visit C (other browser or computer)")
    args = parser.parse_args(argv)

    try:
        logs = {name: json.loads(Path(path).read_text(encoding="utf-8"))
                for name, path in (("A", args.a), ("B", args.b), ("C", args.c))}
        api_logs = [read_api_log(path) for path in (args.a, args.b, args.c)]
        with (DATA / "known_trackers.csv").open(encoding="utf-8", newline="") as file:
            trackers = list(csv.DictReader(file))
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read a file: {error}")
        return 1

    own_sites = {site_of(address) for address in [args.site, *args.also]}
    rows = compare(logs, own_sites, trackers, api_logs)

    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / "result.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    ghost_sites = sorted({row["site"] for row in rows if row["verdict"] == "ghost ID"})
    possible_sites = sorted({row["site"] for row in rows if row["verdict"] == "possible ghost ID"} - set(ghost_sites))
    about = {
        "chatbot": args.site,
        "sample": args.site == SAMPLE_SITE,
        "requests": {name: len(har.get("log", {}).get("entries", [])) for name, har in logs.items()},
        "ghost_sites": ghost_sites,
        "possible_ghost_sites": possible_sites,
        "feature_logs": any(api_logs),
    }
    (OUTPUT / "about.json").write_text(json.dumps(about, indent=2), encoding="utf-8")

    print(f"{len(ghost_sites)} outside companies recognised the device: {', '.join(ghost_sites) or 'none'}.")
    if possible_sites:
        print(f"Possibly also: {', '.join(possible_sites)} (same ID in both browsers, and fingerprinting features used).")
    print("Results saved to output/result.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
