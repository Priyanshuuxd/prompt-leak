"""Catch a ghost ID: proof, not suspicion. Run after `collect.py <address> --all --plant`.

The visits ran in this order, all Chromium, same version, same network, minutes apart:
  A real device, F made-up device 1, B real device, G made-up device 1, H made-up device 2 (and C Firefox).
Only the device details differ between them. A code is CAUGHT when it
  - is the same in A and B (the real device) and absent in F, G and H, and
  - the same site gets another code that is the same in F and G (made-up device 1) and absent in A, B and H.
So the code changes exactly when the device details change, and stays when they stay: it is built from them.
Because the visits are interleaved (A, F, B, G, H), a code that only changes with time cannot do this.

Also reported:
  - a made-up value (TestGPU 4141, 13 cores, screen 1371x917...) found raw in the traffic: the page sent device details
  - with --other <folder of another computer's visit_A.har ...>: a suspect that shows up there too is a site label, cleared
Writes output/caught.csv.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from backend import OUTPUT, TOKEN, entries_by_site, ids_by_site, site_of, texts_of

REAL, FAKE1, FAKE2 = ("A", "B"), ("F", "G"), ("H",)
WINDOWS = ["A", "B", "F", "G", "H", "C"]
PLANTED_MARKS = {"TestGPU 4141": "made-up graphics card 1", "TestGPU 7272": "made-up graphics card 2",
                 "GhostTest": "made-up graphics card maker", "1371x917": "made-up screen 1", "1543x1027": "made-up screen 2"}
COLUMNS = ["site", "where", "value", "seen_in", "verdict", "partner", "source"]
# Bot checks that run on the chatbot's own address (Perplexity, Dec 14: Cloudflare's /cdn-cgi/challenge-platform).
BOT_CHECK_PATHS = {"/cdn-cgi/challenge-platform": "Cloudflare bot check"}


def sources(har):
    """{value: address it was sent to, without the query} for one log, to group the pieces of one finding."""
    found = {}
    for _, request, response in entries_by_site(har):
        url = request.get("url", "").split("?")[0]
        text = "\n".join(texts_of(request))
        for token in set(TOKEN.findall(text)):
            found.setdefault(token, url)
    return found


def label(url):
    for path, name in BOT_CHECK_PATHS.items():
        if path in url:
            return f"{name} ({url.split('/')[2]})"
    return url[:80]


def presence(logs, own, first_party=True):
    """{(site, where, value): set of windows}"""
    found = {}
    for name, har in logs.items():
        for (site, where), values in ids_by_site(har, own, first_party).items():
            for value in values:
                found.setdefault((site, where, value), set()).add(name)
    return found


def exactly(seen, wanted, logs):
    """Seen in every wanted window and in no other window that was recorded."""
    return set(wanted) <= seen and not (seen - set(wanted)) & set(logs)


def planted_sent(logs):
    """Made-up values that left the browser raw: {(site, mark): set of windows}."""
    sent = {}
    for name, har in logs.items():
        for site, request, _ in entries_by_site(har):
            text = "\n".join(texts_of(request))
            for mark in PLANTED_MARKS:
                if mark in text or mark.replace("x", "×") in text:
                    sent.setdefault((site, mark), set()).add(name)
    return sent


def judge(logs, own, other_values=frozenset()):
    seen = presence(logs, own)
    real = {k: v for k, v in seen.items() if exactly(v, REAL, logs)}
    fake1 = {k: v for k, v in seen.items() if exactly(v, FAKE1, logs)}
    fake2 = {k: v for k, v in seen.items() if exactly(v, FAKE2, logs)}
    rows = []
    for (site, where, value), windows in sorted(real.items()):
        partners = [v for (s, w, v) in fake1 if s == site and w == where]
        if value in other_values:
            verdict = "cleared: the same on another computer"
        elif partners:
            verdict = "CAUGHT: changes exactly with the device details"
        else:
            verdict = "follows the real device only (no partner code found)"
        rows.append({"site": site, "where": where, "value": value, "seen_in": "".join(sorted(windows)),
                     "verdict": verdict, "partner": partners[0] if partners else ""})
    for (site, where, value), windows in sorted(fake1.items()):
        if not any(r["partner"] == value for r in rows):
            rows.append({"site": site, "where": where, "value": value, "seen_in": "".join(sorted(windows)),
                         "verdict": "follows made-up device 1 only", "partner": ""})
    for (site, mark), windows in sorted(planted_sent(logs).items()):
        rows.append({"site": site, "where": "sent raw", "value": mark, "seen_in": "".join(sorted(windows)),
                     "verdict": f"device details sent: {PLANTED_MARKS[mark]}", "partner": ""})
    order = lambda r: (not r["verdict"].startswith("CAUGHT"), not r["verdict"].startswith("device"), r["site"])
    return sorted(rows, key=order), len(fake2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", required=True, help="the chatbot's own address")
    parser.add_argument("--also", action="append", default=[], help="another address the chatbot owns")
    parser.add_argument("--logs", required=True, help="folder with visit_A, B, F, G, H (and C) .har")
    parser.add_argument("--other", help="folder with visit_A.har (and more) from ANOTHER computer, to clear site labels")
    parser.add_argument("--output", default=str(OUTPUT), help="folder for caught.csv")
    args = parser.parse_args(argv)
    logs_dir = Path(args.logs)
    own = {site_of(a) for a in [args.site, *args.also]}
    try:
        logs = {n: json.loads((logs_dir / f"visit_{n}.har").read_text(encoding="utf-8"))
                for n in WINDOWS if (logs_dir / f"visit_{n}.har").exists()}
        other = set()
        if args.other:
            for path in Path(args.other).glob("visit_*.har"):
                for values in ids_by_site(json.loads(path.read_text(encoding="utf-8")), own, True).values():
                    other |= values
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read a file: {error}")
        return 1
    missing = [n for n in ("A", "B", "F", "G", "H") if n not in logs]
    if missing:
        print(f"Missing visits {', '.join(missing)}. Run: collect.py <address> --all --plant")
        return 1
    rows, _ = judge(logs, own, other)
    where_sent = sources(logs["A"])
    for r in rows:
        sent_to = where_sent.get(r["value"], "")
        r["source"] = label(sent_to) if sent_to else ("sent back by the server" if "came back" in r["where"] else "")
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "caught.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    caught = [r for r in rows if r["verdict"].startswith("CAUGHT")]
    raw = [r for r in rows if r["verdict"].startswith("device details sent")]
    findings = {}
    for r in caught:
        findings.setdefault((r["site"], r["source"]), []).append(r)
    print(f"{len(findings)} findings caught ({len(caught)} code pieces):")
    for (site, source), pieces in findings.items():
        print(f"  CAUGHT {site}: {source or 'unknown address'}, {len(pieces)} piece(s)")
    print(f"{len(caught)} ghost IDs caught, {len(raw)} made-up device details sent raw, "
          f"{sum(r['verdict'].startswith('cleared') for r in rows)} cleared by another computer.")
    for r in raw:
        print(f"  {r['verdict'][:40]:40} {r['site']:24} {r['where']:20} {r['value'][:10]}... in {r['seen_in']}")
    print(f"Saved {out / 'caught.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
