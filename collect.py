"""Visit a chatbot in brand-new browsers and save what was sent, all on one laptop.

    python collect.py https://the-chatbot-address --all

runs three visits one after another, each in a fresh browser with no cookies or saved data:
  A = Chromium, B = Chromium again, C = Firefox (a different browser engine)
For every visit it saves the network log (data/real/visit_X.har) and which scripts used
browser features that are typical for fingerprinting (data/real/visit_X_apis.json).
The idea of watching these features comes from DuckDuckGo's Tracker Radar Collector and OpenWPM.

If a page asks "are you a robot?", the script stops and tells you. It never tries to get around it.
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
BROWSER_OF = {"A": "chromium", "B": "chromium", "C": "firefox"}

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


def visit(url, name, message, wait, headless, engine=None):
    REAL.mkdir(parents=True, exist_ok=True)
    har_path = REAL / f"visit_{name}.har"
    apis_path = REAL / f"visit_{name}_apis.json"
    engine = engine or BROWSER_OF[name]
    calls = []
    with sync_playwright() as p:
        browser = getattr(p, engine).launch(headless=headless)
        context = browser.new_context(record_har_path=str(har_path))
        context.expose_binding("__ghostReport", lambda source, api, script: calls.append({"api": api, "script": script}))
        context.add_init_script(WATCH_FINGERPRINT_APIS)
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        time.sleep(wait)
        text = (page.title() + " " + page.inner_text("body")).lower()
        frames = " ".join(frame.url for frame in page.frames).lower()
        if any(word in text for word in ROBOT_CHECK_WORDS) or any(f in frames for f in ROBOT_CHECK_FRAMES):
            context.close()
            browser.close()
            print(f"Visit {name}: the page shows a robot check. Stopped. Collect this visit by hand.")
            return False
        if message:
            box = page.locator("textarea, [contenteditable=true]").first
            if box.count():
                box.click()
                box.type(message, delay=40)
                page.keyboard.press("Enter")
                time.sleep(wait)
        context.close()  # this writes the HAR file
        browser.close()
    apis_path.write_text(json.dumps(calls, indent=1), encoding="utf-8")
    print(f"Visit {name} ({engine}): saved {har_path.name} and {len(calls)} fingerprinting-feature uses")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", help="the chatbot's web address")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--all", action="store_true", help="visits A, B and C, one after another")
    which.add_argument("--visit", choices=["A", "B", "C"], help="only this visit")
    parser.add_argument("--browser", choices=["chromium", "firefox", "webkit"],
                        help="override the browser for --visit (e.g. on another computer)")
    parser.add_argument("--message", default="hello, what is the weather like today",
                        help="what to type into the chat box (nothing private)")
    parser.add_argument("--wait", type=int, default=10, help="seconds to wait after loading and after typing")
    parser.add_argument("--headless", action="store_true", help="no visible window")
    args = parser.parse_args()
    names = ["A", "B", "C"] if args.all else [args.visit]
    for name in names:
        if not visit(args.url, name, args.message, args.wait, args.headless, args.browser):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
