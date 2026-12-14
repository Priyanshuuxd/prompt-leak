"""Visit a chatbot in brand-new browsers and save what was sent, all on one laptop.

    python collect.py https://the-chatbot-address --all

runs three visits one after another, each in a fresh browser with no cookies or saved data:
  A = Chromium, B = Chromium again, C = Firefox (a different browser engine)
and with --vary two more: D = Chromium with another screen size, E = Chromium with another time zone
For every visit it saves the network log (data/real/visit_X.har), which scripts used
browser features that are typical for fingerprinting (data/real/visit_X_apis.json), and what the
browser reports about the device, like screen size and graphics card (data/real/visit_X_device.json).
The idea of watching these features comes from DuckDuckGo's Tracker Radar Collector and OpenWPM.

If a page asks "are you a robot?", the script never tries to get around it. With a visible
browser and --wait-for-me, it pauses so that you can solve the check yourself; otherwise it stops.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REAL = Path(__file__).parent / "data" / "real"
ROBOT_CHECK_WORDS = ("captcha", "are you a robot", "verify you are human", "i'm not a robot",
                     "just a moment", "checking your browser")
# Robot checks often run in a hidden frame, so their words never show on the page itself.
ROBOT_CHECK_FRAMES = ("challenges.cloudflare.com", "hcaptcha.com", "google.com/recaptcha", "arkoselabs.com")
BROWSER_OF = {"A": "chromium", "B": "chromium", "C": "firefox", "D": "chromium", "E": "chromium",
              "F": "chromium", "G": "chromium", "H": "chromium"}
# --vary: the same Chromium with one detail changed, to see which detail a ghost ID depends on.
CHANGE_OF = {
    "D": {"screen": {"width": 2560, "height": 1440}, "viewport": {"width": 1600, "height": 900}},  # other screen size
    "E": {"timezone_id": "America/New_York"},  # other time zone
}

# --plant: F and G pretend to be one made-up device, H another made-up device. Same browser, same
# version, same network as A and B: only the device details change. A code that is the same in A and B,
# the same in F and G, but different between them, is built from the device details: a ghost ID, caught.
# The made-up values are easy to spot if the page sends them raw (TestGPU 4141, 13 cores, screen 1371x917).
PLANTED = {
    "F": {"cores": 13, "memory": 2, "gpu": "ANGLE (GhostTest, TestGPU 4141 Direct3D11)", "vendor": "GhostTest Inc.", "seed": 41},
    "G": {"cores": 13, "memory": 2, "gpu": "ANGLE (GhostTest, TestGPU 4141 Direct3D11)", "vendor": "GhostTest Inc.", "seed": 41},
    "H": {"cores": 7, "memory": 4, "gpu": "ANGLE (GhostTest, TestGPU 7272 Direct3D11)", "vendor": "GhostTest Inc.", "seed": 72},
}
CHANGE_OF.update({"F": {"screen": {"width": 1371, "height": 917}}, "G": {"screen": {"width": 1371, "height": 917}},
                  "H": {"screen": {"width": 1543, "height": 1027}}})
PLANT_ORDER = ["A", "F", "B", "G", "H"]  # interleaved, so a code that only changes with time cannot look like a ghost ID

# Runs before the site's scripts and replaces what they read about the device with the made-up values.
PLANT_DEVICE = """
((P) => {
  const fixed = (owner, prop, value) => { try { Object.defineProperty(owner, prop, {get: () => value, configurable: true}); } catch (e) {} };
  fixed(Navigator.prototype, 'hardwareConcurrency', P.cores);
  fixed(Navigator.prototype, 'deviceMemory', P.memory);
  for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) {
    if (!C) continue;
    const original = C.prototype.getParameter;
    C.prototype.getParameter = function (x) {
      if (x === 37446) return P.gpu;     // UNMASKED_RENDERER_WEBGL
      if (x === 37445) return P.vendor;  // UNMASKED_VENDOR_WEBGL
      return original.call(this, x);
    };
  }
  // Canvas: the same small change for the same made-up device, so a canvas hash changes with the device.
  const toDataURL = HTMLCanvasElement.prototype.toDataURL;
  HTMLCanvasElement.prototype.toDataURL = function (...args) {
    try {
      if (this.width && this.height) {
        const copy = document.createElement('canvas');
        copy.width = this.width; copy.height = this.height;
        const ctx = copy.getContext('2d');
        ctx.drawImage(this, 0, 0);
        const d = ctx.getImageData(0, 0, Math.min(copy.width, 8), Math.min(copy.height, 8));
        for (let i = 0; i < d.data.length; i += 4) d.data[i] ^= (P.seed >> ((i / 4) % 6)) & 1;
        ctx.putImageData(d, 0, 0);
        return toDataURL.apply(copy, args);
      }
    } catch (e) {}
    return toDataURL.apply(this, args);
  };
})(__PROFILE__);
"""

# Runs in every page and frame before the site's own scripts. It only watches: each wrapped
# feature still works normally, and the first call per feature and script is reported once.
WATCH_FINGERPRINT_APIS = """
(() => {
  if (window.__ghostWatching) return;
  window.__ghostWatching = true;
  const seen = new Set();
  const caller = () => {
    for (const line of (new Error().stack || '').split('\\n')) {
      const m = line.match(/(https?:\\/\\/[^\\s)@]+?):\\d+:\\d+/);
      if (m) return m[1];
    }
    return '';
  };
  const report = (api) => {
    const script = caller();
    const key = api + ' ' + script;
    if (seen.has(key) || typeof window.__ghostReport !== 'function') return;
    seen.add(key);
    try { window.__ghostReport(api, script); } catch (e) {}
  };
  const watch = (owner, prop, api) => {
    if (!owner) return;
    const d = Object.getOwnPropertyDescriptor(owner, prop);
    if (!d || !d.configurable) return;
    if (typeof d.value === 'function') {
      const original = d.value;
      d.value = function (...args) { report(api); return original.apply(this, args); };
    } else if (d.get) {
      const original = d.get;
      d.get = function () { report(api); return original.call(this); };
    } else return;
    Object.defineProperty(owner, prop, d);
  };
  watch(window.HTMLCanvasElement && HTMLCanvasElement.prototype, 'toDataURL', 'canvas.toDataURL');
  watch(window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype, 'getImageData', 'canvas.getImageData');
  watch(window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype, 'measureText', 'canvas.measureText (fonts)');
  watch(window.WebGLRenderingContext && WebGLRenderingContext.prototype, 'getParameter', 'webgl.getParameter');
  watch(window.WebGLRenderingContext && WebGLRenderingContext.prototype, 'getExtension', 'webgl.getExtension');
  watch(window.OfflineAudioContext && OfflineAudioContext.prototype, 'startRendering', 'audio.startRendering');
  watch(window.AudioContext && AudioContext.prototype, 'createOscillator', 'audio.createOscillator');
  watch(Navigator.prototype, 'plugins', 'navigator.plugins');
  watch(Navigator.prototype, 'hardwareConcurrency', 'navigator.hardwareConcurrency');
  watch(Navigator.prototype, 'deviceMemory', 'navigator.deviceMemory');
  watch(Navigator.prototype, 'languages', 'navigator.languages');
  watch(Screen.prototype, 'colorDepth', 'screen.colorDepth');
  watch(Screen.prototype, 'availWidth', 'screen.availWidth');
  watch(window.Intl && Intl.DateTimeFormat.prototype, 'resolvedOptions', 'intl.timeZone');
})();
"""


# What this browser reports about the device, so that backend.py can spot these raw details in the traffic.
READ_DEVICE = """() => {
  let gpu = '';
  try {
    const g = document.createElement('canvas').getContext('webgl');
    const info = g.getExtension('WEBGL_debug_renderer_info');
    gpu = info ? g.getParameter(info.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER);
  } catch (e) {}
  return {screen: screen.width + 'x' + screen.height, colorDepth: screen.colorDepth,
          timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone, languages: navigator.languages.join(','),
          cores: navigator.hardwareConcurrency, memory: navigator.deviceMemory || null, gpu: gpu};
}"""


def robot_check(page):
    """True while the page shows a robot check, on the page itself or in a hidden frame."""
    try:
        text = (page.title() + " " + page.inner_text("body")).lower()
    except Exception:  # the page is navigating, e.g. right after a check was solved
        return True
    frames = " ".join(frame.url for frame in page.frames).lower()
    return any(word in text for word in ROBOT_CHECK_WORDS) or any(f in frames for f in ROBOT_CHECK_FRAMES)


def wait_for_person(page, name, minutes=3):
    """Pause until the person has solved the robot check in the visible window."""
    print(f"Visit {name}: a robot check is showing. Please solve it yourself in the browser window. "
          f"Waiting up to {minutes} minutes...")
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        time.sleep(2)
        if not robot_check(page):
            print(f"Visit {name}: check solved, going on.")
            return True
    return False


def can_click(box):
    """True if the chat box is there and nothing (like a cookie screen) covers it."""
    try:
        box.click(timeout=2000, trial=True)
        return True
    except Exception:
        return False


def visit(url, name, message, wait, headless, engine=None, wait_for_me=False, out=REAL):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    har_path = out / f"visit_{name}.har"
    apis_path = out / f"visit_{name}_apis.json"
    device_path = out / f"visit_{name}_device.json"
    device = {}
    engine = engine or BROWSER_OF[name]
    calls = []
    with sync_playwright() as p:
        browser = getattr(p, engine).launch(headless=headless)
        context = browser.new_context(record_har_path=str(har_path), **CHANGE_OF.get(name, {}))
        context.expose_binding("__ghostReport", lambda source, api, script: calls.append({"api": api, "script": script}))
        if name in PLANTED:
            context.add_init_script(PLANT_DEVICE.replace("__PROFILE__", json.dumps(PLANTED[name])))
        context.add_init_script(WATCH_FINGERPRINT_APIS)
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        time.sleep(wait)
        if robot_check(page) and not (wait_for_me and not headless and wait_for_person(page, name)):
            context.close()
            browser.close()
            print(f"Visit {name}: the page shows a robot check. Stopped. "
                  "Run with a visible browser and --wait-for-me to solve it yourself.")
            return False
        time.sleep(wait if wait_for_me else 0)
        try:
            device = page.evaluate(READ_DEVICE)
        except Exception:  # the page is navigating; the details stay unknown for this visit
            pass
        if message:
            box = page.locator("textarea, [contenteditable=true]").first
            if wait_for_me and not headless and not can_click(box):
                print(f"Visit {name}: I can't reach the chat box. If the page shows a cookie choice or a pop-up, "
                      "choose yourself in the browser window. Waiting up to 3 minutes...")
                deadline = time.time() + 180
                while time.time() < deadline and not can_click(box):
                    time.sleep(2)
            try:
                box.click(timeout=10000)
                box.type(message, delay=40)
                page.keyboard.press("Enter")
                time.sleep(wait)
            except Exception:
                print(f"Visit {name}: could not type into the chat box. Saving what was recorded so far.")
        context.close()  # this writes the HAR file
        browser.close()
    apis_path.write_text(json.dumps(calls, indent=1), encoding="utf-8")
    device_path.write_text(json.dumps(device, indent=1), encoding="utf-8")
    print(f"Visit {name} ({engine}): saved {har_path.name} and {len(calls)} fingerprinting-feature uses")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", help="the chatbot's web address")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--all", action="store_true", help="visits A, B and C, one after another")
    which.add_argument("--visit", choices=list(BROWSER_OF), help="only this visit")
    parser.add_argument("--browser", choices=["chromium", "firefox", "webkit"],
                        help="override the browser for --visit (e.g. on another computer)")
    parser.add_argument("--message", default="hello, what is the weather like today",
                        help="what to type into the chat box (nothing private)")
    parser.add_argument("--wait", type=int, default=10, help="seconds to wait after loading and after typing")
    parser.add_argument("--headless", action="store_true", help="no visible window")
    parser.add_argument("--out", default=str(REAL), help="folder for the logs (default data/real)")
    parser.add_argument("--vary", action="store_true",
                        help="with --all: two more Chromium visits, D with another screen size, E with another time zone")
    parser.add_argument("--plant", action="store_true",
                        help="with --all: visits A, F, B, G, H, C. F and G pretend to be one made-up device, H another")
    parser.add_argument("--wait-for-me", action="store_true",
                        help="if a robot check shows, pause so that you can solve it yourself (visible browser only)")
    args = parser.parse_args()
    if args.all and args.plant:
        names = PLANT_ORDER + ["C"] + (["D", "E"] if args.vary else [])
    else:
        names = (["A", "B", "C"] + (["D", "E"] if args.vary else [])) if args.all else [args.visit]
    for name in names:
        if not visit(args.url, name, args.message, args.wait, args.headless, args.browser, args.wait_for_me, args.out):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
