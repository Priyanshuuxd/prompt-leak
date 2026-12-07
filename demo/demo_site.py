"""A made-up chatbot page with made-up trackers whose behaviour is known, as a test for the tool.

    python demo/demo_site.py            (then: python collect.py http://chat.localhost:8765 --all)

Every *.localhost address points to this computer, so one small server plays all the companies:
  chat.localhost         the "chatbot" page (first party), with a chat box
  fp-client.localhost    builds a device code in the browser and sends it out    -> ghost ID, sent
  fp-server.localhost    sends raw device details; its server builds the code
                         and sends it back in a cookie and in the answer          -> ghost ID, came back
  analytics.localhost    a new random visit code every time, plus a fixed site key -> one-time ID, setting
Nothing leaves this computer.
"""
import hashlib
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

PORT = 8765

PAGE = """<!doctype html><html><head><title>Demo chatbot</title></head><body>
<h1>Demo chatbot</h1><textarea placeholder="Ask me anything"></textarea>
<script src="http://fp-client.localhost:{port}/fp.js"></script>
<script src="http://fp-server.localhost:{port}/agent.js"></script>
<script src="http://analytics.localhost:{port}/a.js"></script>
</body></html>"""

# Style 1: the browser builds the code from canvas, WebGL, screen and more, and sends it.
FP_CLIENT = """(() => {
  const c = document.createElement('canvas'); c.width = 240; c.height = 60;
  const x = c.getContext('2d'); x.textBaseline = 'top'; x.font = '16px Arial';
  x.fillStyle = '#f60'; x.fillRect(100, 1, 62, 20); x.fillStyle = '#069'; x.fillText('Ghost ID demo 123', 2, 15);
  let gl = '';
  try { const g = document.createElement('canvas').getContext('webgl');
        gl = g.getParameter(g.VERSION) + g.getParameter(g.SHADING_LANGUAGE_VERSION); } catch (e) {}
  const parts = [c.toDataURL(), gl, screen.width + 'x' + screen.height, screen.colorDepth,
                 navigator.hardwareConcurrency, navigator.languages.join(','),
                 Intl.DateTimeFormat().resolvedOptions().timeZone, navigator.userAgent].join('|');
  let h1 = 0x811c9dc5, h2 = 0x01000193;
  for (let i = 0; i < parts.length; i++) {
    h1 = Math.imul(h1 ^ parts.charCodeAt(i), 16777619) >>> 0;
    h2 = Math.imul(h2 + parts.charCodeAt(i), 2246822519) >>> 0;
  }
  const code = 'fpv1' + h1.toString(16).padStart(8, '0') + h2.toString(16).padStart(8, '0');
  new Image().src = 'http://fp-client.localhost:PORT/hit?vid=' + code;
})();"""

# Style 2: the browser only sends raw details; the server builds the code and sends it back.
FP_SERVER = """(() => {
  const details = {screen: screen.width + 'x' + screen.height, colorDepth: screen.colorDepth,
    cores: navigator.hardwareConcurrency, languages: navigator.languages.join(','),
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone, userAgent: navigator.userAgent};
  fetch('http://fp-server.localhost:PORT/identify', {method: 'POST', credentials: 'include',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify(details)});
})();"""

# Harmless on purpose: a random code per visit and a fixed site key.
ANALYTICS = """(() => {
  const visit = 'v' + Math.random().toString(36).slice(2) + Date.now().toString(36);
  new Image().src = 'http://analytics.localhost:PORT/p?site=SITEKEY7demo&visit=' + visit;
})();"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, body, kind, extra=()):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        origin = self.headers.get("Origin")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        for name, value in extra:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send("", "text/plain")

    def do_GET(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        port = self.server.server_address[1]
        scripts = {"fp-client.localhost": FP_CLIENT, "fp-server.localhost": FP_SERVER,
                   "analytics.localhost": ANALYTICS}
        if host == "chat.localhost":
            self.send(PAGE.format(port=port), "text/html")
        elif host in scripts and self.path.endswith(".js"):
            self.send(scripts[host].replace("PORT", str(port)), "application/javascript")
        else:
            self.send("", "image/gif")

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            details = json.loads(raw or b"{}")
        except ValueError:
            details = {}
        code = "srv1" + hashlib.sha256(json.dumps(details, sort_keys=True).encode()).hexdigest()[:20]
        self.send(json.dumps({"visitorId": code}), "application/json",
                  [("Set-Cookie", f"fpid={code}; Path=/; SameSite=None")])


def start(port=PORT):
    """Start the demo in the background; returns the server (call .shutdown() to stop)."""
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    start(port)
    print(f"Demo chatbot running at http://chat.localhost:{port} (Ctrl+C to stop)")
    try:
        Thread(target=lambda: None).join()
        import time
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
