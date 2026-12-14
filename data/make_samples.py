"""Writes the fictional sample visits in data/. Nothing here is real traffic."""
import json
from pathlib import Path

HERE = Path(__file__).parent


def entry(url, method="GET", headers=None, body=None, answer=None, answer_headers=None, answer_type="application/json"):
    request = {"method": method, "url": url,
               "headers": [{"name": k, "value": v} for k, v in (headers or {}).items()]}
    if body:
        request["postData"] = {"mimeType": "application/json", "text": body}
    response = {"status": 200, "headers": [{"name": k, "value": v} for k, v in (answer_headers or {}).items()],
                "content": {"mimeType": answer_type, "text": answer or ""}}
    return {"request": request, "response": response}


def har(fp, dc, session, ref, visitor, request_id, device_cookie, gpu, bundle, robot_check=False):
    entries = [
        entry(f"https://chat.example/c/{session}"),
        entry(f"https://api.chat.example/send?session={session}", "POST", body=json.dumps({"text": "hello", "gpu": gpu}),
              answer_headers={"Set-Cookie": f"__dev={device_cookie}; Path=/"}),
        # A cookie with the page address in base64, the same for everyone (meta.ai, Dec 14); Firefox did not get it.
        entry("https://chat.example/", answer_type="text/html",
              answer_headers={"Set-Cookie": "cycle=1797262518212~aHR0cHM6Ly9jaGF0LmV4YW1wbGUv; Max-Age=600"} if "UHD" in gpu else {}),
        # A load-balancer cookie: both Chromium windows hit the same server machine (copilot.com, Dec 14).
        entry("https://api.chat.example/hello", answer_headers={"Set-Cookie": "ASLBSA=0003482c8e1f7a9b" if "UHD" in gpu else "ASLBSA=0007d51e2c4a9f30"}),
        # The chatbot's own script sends a device code home in a header: same in both Chromium windows.
        entry("https://api.chat.example/telemetry", "POST",
              headers={"X-Device-Hash": "Fp1sT9pArTy4Hk2W" if "UHD" in gpu else "Fp1sT0fFoxX7Rq3N"}),
        entry("https://www.googletagmanager.com/gtm.js?id=GTM-K7XQ2PL"),
        entry(f"https://fp.adnet-example.test/collect?fpid={fp}&ev=pageview", headers={"Referer": "https://chat.example/"}),
        entry("https://fp.adnet-example.test/beacon", "POST", body=json.dumps({"device": fp, "screen": "1920x1080"})),
        entry("https://fp.adnet-example.test/hw?dv=Hw8Ks2Lp0Qn4Zt6X"),
        entry(f"https://stats.g.doubleclick.net/g/collect?cid={dc}&tid=G-CHATEX1"),
        entry("https://in.hotjar.com/api/v2/client/sites/3829471/visit-data", "POST", body=json.dumps({"r_value": ref})),
        # A server-side fingerprinter: the browser sends only raw details, the code comes back.
        entry("https://api.visitor-id.test/identify", "POST",
              body=json.dumps({"screen": "1920x1080", "timeZone": "Europe/Berlin"}),
              answer=json.dumps({"visitorId": visitor}),
              answer_headers={"Set-Cookie": f"vid={visitor}; Path=/", "X-Request-Id": request_id}),
        # A site key in a script's address, the same for every visitor (Microsoft Clarity on Copilot, Dec 7).
        entry("https://www.clarity.ms/tag/xb4wsyn0y3", answer="/* clarity */", answer_type="application/javascript",
              answer_headers={"X-File-Id": "96f935fc-c01e-0066-480d-8561fb000000"}),
        # Chromium and Firefox get different script files; their names leak into other requests (Copilot, Dec 7).
        entry(f"https://res.cdn.office.net/bundles/{bundle}.js", answer="/* app */", answer_type="application/javascript"),
        entry("https://res.cdn.office.net/bundles/chunk.css", headers={"Referer": f"https://res.cdn.office.net/bundles/{bundle}.js"}),
        # A file name inside an answer (Google sign-in config, loaded by Chromium only; Perplexity, Dec 7).
        entry("https://accounts.google.com/gsi/fedcm/config", answer='{"icons": [{"url": "https://accounts.google.com/gsi-static/google-logo_40.png"}]}')
        if "UHD" in gpu else entry("https://accounts.google.com/gsi/status"),
        # A cached JSON answer: the CDN served the same copy, trace ID included, to both Chromium windows (Perplexity, Dec 7).
        entry("https://fscdn.eppo-example.test/api/flag-config/v1/config", answer='{"flags": {}}',
              answer_headers={"X-Cloud-Trace-Context": "fb5ab6adc96bd8fa3d346394" if "UHD" in gpu else "a7c3e19bd2f04c5e8b1d9f20",
                              "Age": "41", "X-Cache-Hits": "56"}),
        # A cached image: the CDN gives everyone the same copy, request ID included (Copilot, Dec 7).
        entry(f"https://res.cdn.office.net/images/{'logo' if 'Intel(R) UHD' in gpu else 'logo-ff'}.png", answer_type="image/png",
              answer_headers={"X-Ms-Request-Id": "1c36fd91-501e-003e-48ba-4e68e8000000" if "UHD" in gpu else "d418f056-701e-0016-34ee-4e0940000000"}),
    ]
    if robot_check:  # a Cloudflare bot check, shown to Chromium only, as on chatgpt.com on Dec 7
        entries.append(entry("https://challenges.cloudflare.com/turnstile/v0/api.js?sitekey=0x4AAAAAAADnPIDROrmt1Wwj"))
    return {"log": {"version": "1.2", "creator": {"name": "fictional sample"}, "entries": entries}}


FINGERPRINT_SCRIPT = "https://fp.adnet-example.test/fp.js"
APIS = [{"api": api, "script": FINGERPRINT_SCRIPT} for api in
        ("canvas.toDataURL", "webgl.getParameter", "audio.startRendering", "navigator.plugins", "screen.colorDepth")]
APIS.append({"api": "navigator.languages", "script": "https://www.googletagmanager.com/gtm.js?id=GTM-K7XQ2PL"})
APIS += [{"api": api, "script": "https://www.clarity.ms/tag/xb4wsyn0y3"} for api in
         ("intl.timeZone", "navigator.deviceMemory", "navigator.hardwareConcurrency")]

CHROMIUM_GPU = "ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)"
FIREFOX_GPU = "Intel(R) HD Graphics 400"
VISITS = {
    "A": ("gh7Kq2ZpW9xLm4Rt", "a91Fx03KdLq7ZmPw", "s1Tq9Vx2Lw8Kp0Za", "r4Nd0mV1s1tAAAA1",
          "vX3kP9mQ2rT7wZ5n", "req7Aa1Bb2Cc3Dd4", "dEv1Ce7Kq2Zp9Lm4", CHROMIUM_GPU, "unauth-faq-48dfb92981"),
    "B": ("gh7Kq2ZpW9xLm4Rt", "Zq52LmPx81BvRt0c", "s7Hc3Pq6Yt1Wm9Bd", "r4Nd0mV1s1tBBBB2",
          "vX3kP9mQ2rT7wZ5n", "req8Ee5Ff6Gg7Hh8", "dEv1Ce7Kq2Zp9Lm4", CHROMIUM_GPU, "unauth-faq-48dfb92981"),
    "C": ("Qz81LmNb07TyXc5V", "Kp04XnWq73DfHs9j", "s2Lm8Qz5Rx3Vn7Kc", "r4Nd0mV1s1tCCCC3",
          "vB8nL4cH6jD1sF0g", "req9Ii9Jj0Kk1Ll2", "dEv2Xy5Wq8Rt1Uo3", FIREFOX_GPU, "unauth-faq-7c2e10ab33"),
}
for name, values in VISITS.items():
    (HERE / f"visit_{name}.har").write_text(json.dumps(har(*values, robot_check=name != "C"), indent=1), encoding="utf-8")
    (HERE / f"visit_{name}_apis.json").write_text(json.dumps(APIS, indent=1), encoding="utf-8")
    # What the browser itself reported about the device in this visit (saved by collect.py).
    device = {"screen": "1920x1080", "timeZone": "Europe/Berlin", "languages": "de-DE,de,en-US,en", "gpu": values[-2]}
    (HERE / f"visit_{name}_device.json").write_text(json.dumps(device, indent=1), encoding="utf-8")
print("Wrote the sample visits A, B and C.")
