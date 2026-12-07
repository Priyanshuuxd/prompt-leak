"""Writes the fictional sample visits in data/. Nothing here is real traffic."""
import json
from pathlib import Path

HERE = Path(__file__).parent


def entry(url, method="GET", headers=None, body=None):
    request = {"method": method, "url": url,
               "headers": [{"name": k, "value": v} for k, v in (headers or {}).items()]}
    if body:
        request["postData"] = {"mimeType": "application/json", "text": body}
    return {"request": request}


def har(fp, dc, session, ref, robot_check=False):
    entries = [
        entry(f"https://chat.example/c/{session}"),
        entry(f"https://api.chat.example/send?session={session}", "POST", body='{"text":"hello"}'),
        entry("https://www.googletagmanager.com/gtm.js?id=GTM-K7XQ2PL"),
        entry(f"https://fp.adnet-example.test/collect?fpid={fp}&ev=pageview", headers={"Referer": "https://chat.example/"}),
        entry("https://fp.adnet-example.test/beacon", "POST", body=json.dumps({"device": fp, "screen": "1920x1080"})),
        entry("https://fp.adnet-example.test/hw?dv=Hw8Ks2Lp0Qn4Zt6X"),
        entry(f"https://stats.g.doubleclick.net/g/collect?cid={dc}&tid=G-CHATEX1"),
        entry("https://in.hotjar.com/api/v2/client/sites/3829471/visit-data", "POST", body=json.dumps({"r_value": ref})),
    ]
    if robot_check:  # a Cloudflare bot check, shown to Chromium only, as on chatgpt.com on Dec 7
        entries.append(entry("https://challenges.cloudflare.com/turnstile/v0/api.js?sitekey=0x4AAAAAAADnPIDROrmt1Wwj"))
    return {"log": {"version": "1.2", "creator": {"name": "fictional sample"}, "entries": entries}}


FINGERPRINT_SCRIPT = "https://fp.adnet-example.test/fp.js"
APIS = [{"api": api, "script": FINGERPRINT_SCRIPT} for api in
        ("canvas.toDataURL", "webgl.getParameter", "audio.startRendering", "navigator.plugins", "screen.colorDepth")]
APIS.append({"api": "navigator.languages", "script": "https://www.googletagmanager.com/gtm.js?id=GTM-K7XQ2PL"})

VISITS = {
    "A": ("gh7Kq2ZpW9xLm4Rt", "a91Fx03KdLq7ZmPw", "s1Tq9Vx2Lw8Kp0Za", "r4Nd0mV1s1tAAAA1"),
    "B": ("gh7Kq2ZpW9xLm4Rt", "Zq52LmPx81BvRt0c", "s7Hc3Pq6Yt1Wm9Bd", "r4Nd0mV1s1tBBBB2"),
    "C": ("Qz81LmNb07TyXc5V", "Kp04XnWq73DfHs9j", "s2Lm8Qz5Rx3Vn7Kc", "r4Nd0mV1s1tCCCC3"),
}
for name, values in VISITS.items():
    (HERE / f"visit_{name}.har").write_text(json.dumps(har(*values, robot_check=name != "C"), indent=1), encoding="utf-8")
    (HERE / f"visit_{name}_apis.json").write_text(json.dumps(APIS, indent=1), encoding="utf-8")
print("Wrote the sample visits A, B and C.")
