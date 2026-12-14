"""Ghost ID detector: who recognises my device after I clear everything?

Reads three network logs (HAR files):
  A = fresh private window on my computer
  B = another fresh private window, same computer
  C = a different browser engine (Firefox) on the same laptop, or a different computer
and, if present, which scripts used fingerprinting features in each visit (visit_X_apis.json)
and what the browser itself reported about the device (visit_X_device.json).

It looks in three places:
  sent                 ID-like values the browser sends to outside companies
  came back            ID-like values servers send back (cookies, headers, short answers),
                       the only way to see a code that a server builds from raw details
  device details sent  the device's own screen size, time zone, languages or graphics card,
                       found in what was sent, also to the chatbot itself
Writes output/result.csv and output/about.json.
"""
import argparse
import base64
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
COLUMNS = ["site", "company", "category", "value", "where", "in_A", "in_B", "in_C", "fingerprint_features", "verdict"]
MIN_LENGTH = 8  # shorter values match by chance too often
FINGERPRINTER = 3  # a company whose scripts use this many fingerprinting features
SKIP_HEADERS = {"user-agent", "accept", "accept-language", "accept-encoding", "host",
                "content-type", "content-length", "origin", "connection"}
TOKEN = re.compile(r"[A-Za-z0-9_\-]+")
# A file name like google-logo_40.png or app-48dfb92981.js inside any text: it names a file, not a visitor.
FILE_NAME = re.compile(r"[A-Za-z0-9_\-]+\.(?:js|css|png|jpe?g|gif|svg|webp|ico|woff2?|ttf|map|json)\b", re.IGNORECASE)
# Answer headers that say nothing about the visitor.
SKIP_ANSWER_HEADERS = {"date", "etag", "last-modified", "expires", "cache-control", "content-type",
                       "content-length", "content-encoding", "server", "vary", "age", "connection",
                       "keep-alive", "transfer-encoding", "alt-svc", "strict-transport-security",
                       "access-control-allow-origin", "access-control-allow-credentials",
                       "access-control-allow-headers", "access-control-allow-methods",
                       "access-control-expose-headers", "x-content-type-options", "content-security-policy"}
ANSWER_TYPES = ("json", "text/plain")  # scripts, pages and styles are the same files for everyone
MAX_ANSWER = 20_000  # characters of an answer that are read
CHATBOT_ITSELF = "the chatbot itself"
# Load-balancer cookies name the server machine that answered, not the visitor (ASLBSA on copilot.com, Dec 14).
SERVER_COOKIES = ("aslbsa", "arraffinity", "awsalb", "awselb", "bigipserver", "__cflb", "ak_bmsc")
# Bot-check companies: their codes show up only when a visit is challenged, which is not tracking.
ROBOT_CHECK_SITES = {"cloudflare.com", "hcaptcha.com", "arkoselabs.com"}


def site_of(host):
    """Reduce a host like fp.adnet-example.test to its site, adnet-example.test."""
    parts = host.lower().rstrip(".").split(".")
    if len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "ac", "gov", "net"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def encoded_text(token):
    """Base64 that decodes to readable text with an address in it, like aHR0cHM6Ly93d3cubWV0YS5haS8
    (https://www.meta.ai/): it hides the page address, not a visitor (meta.ai, Dec 14)."""
    try:
        text = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode("ascii")
    except ValueError:
        return False
    return text.isprintable() and ("://" in text or text.startswith("/"))


def looks_like_an_id(token):
    """Long, and a mix of letters and digits: plain words, plain numbers and encoded addresses are left out."""
    letters = sum(ch.isalpha() for ch in token)
    digits = sum(ch.isdigit() for ch in token)
    return len(token) >= MIN_LENGTH and letters >= 2 and digits >= 1 and not encoded_text(token)


def texts_of(request, with_path=True):
    """Every part of a request that can carry an ID: address, headers, body."""
    url = request.get("url", "")
    parts = urlsplit(url)
    yield unquote(parts.query)
    if with_path:
        yield unquote(parts.path)
    for header in request.get("headers", []):
        if header.get("name", "").lower() not in SKIP_HEADERS:
            yield unquote(header.get("value") or "")
    post = request.get("postData") or {}
    yield post.get("text") or ""
    for param in post.get("params") or []:
        yield param.get("value") or ""


def texts_of_answer(response, cookies_only=False):
    """Every part of a server's answer that can carry an ID: cookies, headers, short text answers."""
    for header in response.get("headers", []):
        name = header.get("name", "").lower()
        value = header.get("value") or ""
        if name == "set-cookie" and value.strip().lower().startswith(SERVER_COOKIES):
            continue
        if name == "set-cookie" or (not cookies_only and name not in SKIP_ANSWER_HEADERS):
            yield unquote(value)
    content = response.get("content") or {}
    if not cookies_only and content.get("encoding") != "base64" \
            and any(kind in (content.get("mimeType") or "") for kind in ANSWER_TYPES):
        yield (content.get("text") or "")[:MAX_ANSWER]


STATIC_TYPES = ("javascript", "text/css", "image/", "font/", "video/", "audio/")
STATIC_ENDINGS = (".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".woff", ".woff2", ".ttf")


def is_script(request, response):
    """A script file: the codes in its address (like clarity.ms/tag/xb4wsyn0y3) are site keys, the same for everyone."""
    kind = ((response.get("content") or {}).get("mimeType") or "").lower()
    return "javascript" in kind or urlsplit(request.get("url", "")).path.endswith(".js")


def is_static(request, response):
    """A script, style, image, font or media file. Its headers describe the file (a CDN gives everyone
    the same cached copy, request ID included), so only the cookies it sets can be about the visitor."""
    kind = ((response.get("content") or {}).get("mimeType") or "").lower()
    path = urlsplit(request.get("url", "")).path.lower()
    return any(t in kind for t in STATIC_TYPES) or path.endswith(STATIC_ENDINGS)


def from_cache(response):
    """Served from a cache: everyone who asked in the same minutes got this very copy, IDs in its headers included."""
    for header in response.get("headers", []):
        name, value = header.get("name", "").lower(), (header.get("value") or "").strip().lower()
        if (name == "age" or name.endswith("hits")) and value.isdigit() and int(value) > 0:
            return True
        if "cache" in name and "hit" in value:
            return True
    return False


def entries_by_site(har):
    """(site, request, response) for every entry, robot-check companies left out."""
    for item in har.get("log", {}).get("entries", []):
        request = item.get("request", {})
        host = urlsplit(request.get("url", "")).hostname
        if host and site_of(host) not in ROBOT_CHECK_SITES:
            yield site_of(host), request, item.get("response") or {}


def file_names(har):
    """Every ID-like piece of a script or style file's name: the browser engine decides which file it gets,
    and the name then shows up in other requests too (as the Referer, for example)."""
    names = set()
    for _, request, response in entries_by_site(har):
        if is_script(request, response) or urlsplit(request.get("url", "")).path.endswith(".css"):
            names.update(TOKEN.findall(unquote(urlsplit(request.get("url", "")).path)))
    return names


def ids_by_site(har, own_sites, first_party=False):
    """{(site, where): set of ID-like values} in one log.
    Sent: only to outside sites, or with first_party also to the chatbot itself ("sent to the chatbot").
    Came back: from outside sites, and cookies set by the chatbot itself.
    Script and style file names are left out, and so are the headers of static files (only their cookies count)."""
    found = {}
    skip = file_names(har)
    for site, request, response in entries_by_site(har):
        own = site in own_sites
        texts = {"came back": list(texts_of_answer(response, cookies_only=own or is_static(request, response) or from_cache(response)))}
        if not own:
            texts["sent"] = list(texts_of(request, with_path=not is_script(request, response)))
        elif first_party and not is_static(request, response):
            # The chatbot's own scripts can build a device code and send it home (paskn on #9, Dec 14: it counts).
            texts["sent to the chatbot"] = list(texts_of(request, with_path=False))
        for where, parts in texts.items():
            values = found.setdefault((site, where), set())
            for text in parts:
                text = FILE_NAME.sub(" ", text)
                values.update(token for token in TOKEN.findall(text) if looks_like_an_id(token) and token not in skip)
    return found


def detail_patterns(device):
    """{label: pattern} for the device details that are specific enough to recognise in traffic."""
    patterns = {}
    width, _, height = (device.get("screen") or "").partition("x")
    if width.isdigit() and height.isdigit():
        patterns[f"screen {width}x{height}"] = re.compile(rf"(?<!\d){width}\D{{1,20}}{height}(?!\d)")
    zone = device.get("timeZone") or ""
    if "/" in zone:  # "UTC" alone is in every date
        patterns[f"time zone {zone}"] = re.compile(re.escape(zone))
    languages = device.get("languages") or ""
    if "," in languages:  # a single "en-US" is too common to mean anything
        patterns[f"languages {languages}"] = re.compile(re.escape(languages))
    gpu = device.get("gpu") or ""
    if len(gpu) >= 12:
        patterns[f"graphics card {gpu}"] = re.compile(re.escape(gpu))
    return patterns


def details_by_site(har, device):
    """{site: set of device-detail labels} found in what was sent, the chatbot itself included."""
    patterns = detail_patterns(device)
    found = {}
    for site, request, _ in entries_by_site(har):
        text = "\n".join(texts_of(request))
        for label, pattern in patterns.items():
            if pattern.search(text):
                found.setdefault(site, set()).add(label)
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


def read_beside(har_path, suffix, empty):
    """visit_A.har -> visit_A<suffix> beside it; `empty` if there is none."""
    path = Path(har_path).with_name(Path(har_path).stem + suffix)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty


def read_api_log(har_path):
    return read_beside(har_path, "_apis.json", [])


def read_device(har_path):
    return read_beside(har_path, "_device.json", {})


def find_tracker(site, trackers):
    for tracker in trackers:
        known = tracker["domain"].strip().lower()
        if site == known or site.endswith("." + known):
            return tracker
    return None


WHERE_ORDER = ["sent", "sent to the chatbot", "came back"]


def compare(logs, own_sites, trackers, api_logs=(), devices=None, first_party=False):
    devices = devices or {}
    seen = {name: ids_by_site(har, own_sites, first_party) for name, har in logs.items()}
    details = {name: details_by_site(har, devices.get(name, {})) for name, har in logs.items()}
    features = features_by_site(api_logs)

    def describe(site):
        if site in own_sites:
            return CHATBOT_ITSELF, "first party"
        tracker = find_tracker(site, trackers)
        return (tracker["company"], tracker["category"]) if tracker else ("Unknown", "unknown")

    def row(site, value, where, flags, result):
        company, category = describe(site)
        return {"site": site, "company": company, "category": category, "value": value, "where": where,
                **{f"in_{name}": "yes" if flags[name] else "no" for name in "ABC"},
                "fingerprint_features": len(features.get(site, set())), "verdict": result}

    # A value counts once per site: in a visit if it was sent or came back there.
    where_of = {}
    for found in seen.values():
        for (site, where), values in found.items():
            for value in values:
                where_of.setdefault((site, value), set()).add(where)
    rows = []
    for (site, value), wheres in sorted(where_of.items()):
        flags = {name: any(value in seen[name].get((site, where), set()) for where in wheres) for name in "ABC"}
        where = " and ".join(sorted(wheres, key=WHERE_ORDER.index))
        rows.append(row(site, value, where, flags,
                        verdict(flags["A"], flags["B"], flags["C"], len(features.get(site, set())))))
    labels = {(site, label) for found in details.values() for site, found_labels in found.items()
              for label in found_labels}
    for site, label in sorted(labels):
        flags = {name: label in details[name].get(site, set()) for name in "ABC"}
        rows.append(row(site, label, "device details sent", flags, "device details sent"))
    order = {"ghost ID": 0, "possible ghost ID": 1, "device details sent": 2, "one-time ID": 3, "setting": 4}
    return sorted(rows, key=lambda row: (order[row["verdict"]], row["site"], row["value"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Which outside companies recognise my device?")
    parser.add_argument("--site", default=SAMPLE_SITE, help="the chatbot's own address, not counted")
    parser.add_argument("--also", action="append", default=[], help="another address the chatbot owns")
    parser.add_argument("--a", default=str(DATA / "visit_A.har"), help="log of visit A")
    parser.add_argument("--b", default=str(DATA / "visit_B.har"), help="log of visit B")
    parser.add_argument("--c", default=str(DATA / "visit_C.har"), help="log of visit C (other browser or computer)")
    parser.add_argument("--output", default=str(OUTPUT), help="folder for result.csv and about.json")
    parser.add_argument("--first-party", action="store_true",
                        help="also read what the page sends to the chatbot itself (headers, bodies, addresses)")
    args = parser.parse_args(argv)
    output = Path(args.output)

    try:
        logs = {name: json.loads(Path(path).read_text(encoding="utf-8"))
                for name, path in (("A", args.a), ("B", args.b), ("C", args.c))}
        api_logs = [read_api_log(path) for path in (args.a, args.b, args.c)]
        devices = {name: read_device(path) for name, path in (("A", args.a), ("B", args.b), ("C", args.c))}
        with (DATA / "known_trackers.csv").open(encoding="utf-8", newline="") as file:
            trackers = list(csv.DictReader(file))
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read a file: {error}")
        return 1

    own_sites = {site_of(address) for address in [args.site, *args.also]}
    rows = compare(logs, own_sites, trackers, api_logs, devices, args.first_party)

    output.mkdir(parents=True, exist_ok=True)
    (output / "which_detail.csv").unlink(missing_ok=True)  # belonged to an earlier run
    with (output / "result.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    ghost_sites = sorted({row["site"] for row in rows if row["verdict"] == "ghost ID"})
    possible_sites = sorted({row["site"] for row in rows if row["verdict"] == "possible ghost ID"} - set(ghost_sites))
    detail_sites = sorted({row["site"] for row in rows if row["verdict"] == "device details sent"})
    about = {
        "chatbot": args.site,
        "sample": args.site == SAMPLE_SITE,
        "requests": {name: len(har.get("log", {}).get("entries", [])) for name, har in logs.items()},
        "ghost_sites": ghost_sites,
        "possible_ghost_sites": possible_sites,
        "device_detail_sites": detail_sites,
        "feature_logs": any(api_logs),
        "device_logs": any(devices.values()),
        "first_party": args.first_party,
    }
    (output / "about.json").write_text(json.dumps(about, indent=2), encoding="utf-8")

    print(f"{len(ghost_sites)} sites recognised the device: {', '.join(ghost_sites) or 'none'}.")
    if possible_sites:
        print(f"Possibly also: {', '.join(possible_sites)} (same ID in both browsers, and fingerprinting features used).")
    if detail_sites:
        print(f"Raw device details were sent to: {', '.join(detail_sites)}.")
    print(f"Results saved to {output / 'result.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
