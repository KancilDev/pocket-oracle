#!/usr/bin/env python3
"""Pocket Oracle: a tiny fun app with a JSON API and a page that uses it.

Endpoints:
  GET  /               HTML page (fortune + dice roller)
  GET  /api/health     {"status": "ok", ...}
  GET  /api/fortune    {"fortune": "...", "lucky_number": n}
  POST /api/roll       body {"sides": 6, "count": 2} -> {"rolls": [...], "total": n}
Stdlib only, no dependencies.
"""
import json
import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
STARTED = time.time()

FORTUNES = [
    "A bug you thought was impossible is about to reveal itself.",
    "Someone will compliment your commit message today.",
    "The tea you are about to make will be exactly right.",
    "Unexpected good news arrives before lunch.",
    "Your next idea is better than you think. Write it down.",
    "A small refactor will save a big headache.",
    "Adventure is nearby, probably in a side project.",
    "You will finish the thing you started on Tuesday.",
]

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pocket Oracle</title>
<style>
  body{font-family:system-ui,sans-serif;background:#1d1b2e;color:#f4f1ff;margin:0;
       min-height:100vh;display:flex;align-items:center;justify-content:center}
  main{background:#2a2745;border-radius:16px;padding:2rem;max-width:460px;width:90%;
       box-shadow:0 10px 40px #0006}
  h1{margin:0 0 .25rem;font-size:1.8rem}
  p.sub{margin:0 0 1.5rem;color:#b9b3dd}
  .fortune{background:#352f5c;border-radius:12px;padding:1.2rem;min-height:4rem;font-size:1.1rem}
  .meta{font-size:.85rem;color:#9e97c9;margin-top:.5rem}
  button{background:#ff8a5b;color:#1d1b2e;border:0;border-radius:10px;padding:.6rem 1rem;
         font-weight:600;cursor:pointer;margin:.3rem .3rem 0 0}
  button:hover{filter:brightness(1.08)}
  select{padding:.5rem;border-radius:8px;border:0;margin-top:.3rem}
  .dice{font-size:2.4rem;letter-spacing:.4rem;margin:1rem 0 .3rem;min-height:3rem}
  .err{color:#ff9b9b}
  hr{border:0;border-top:1px solid #443e70;margin:1.5rem 0}
</style></head>
<body><main>
  <h1>🔮 Pocket Oracle</h1>
  <p class="sub">Ask the page for a fortune, or roll some dice.</p>
  <div id="fortune" class="fortune">Loading your fortune…</div>
  <div class="meta" id="lucky"></div>
  <button id="again">New fortune</button>
  <hr>
  <label>Sides
    <select id="sides">
      <option>4</option><option selected>6</option><option>8</option><option>12</option><option>20</option>
    </select></label>
  <label style="margin-left:.8rem">Dice
    <select id="count"><option>1</option><option selected>2</option><option>3</option><option>4</option></select></label>
  <div><button id="roll">Roll 🎲</button></div>
  <div class="dice" id="dice"></div>
  <div class="meta" id="total"></div>
  <div class="err" id="err"></div>
</main>
<script>
const $ = id => document.getElementById(id);
const showErr = m => $("err").textContent = m || "";

async function getFortune() {
  try {
    const r = await fetch("/api/fortune");
    if (!r.ok) throw new Error("HTTP " + r.status);
    const d = await r.json();
    $("fortune").textContent = d.fortune;
    $("lucky").textContent = "Lucky number: " + d.lucky_number;
    showErr("");
  } catch (e) { showErr("Could not reach the API: " + e.message); }
}

async function roll() {
  const body = { sides: +$("sides").value, count: +$("count").value };
  try {
    const r = await fetch("/api/roll", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body)});
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "HTTP " + r.status);
    $("dice").textContent = d.rolls.join("  ");
    $("total").textContent = "Total: " + d.total + "  (d" + d.sides + " x" + d.count + ")";
    showErr("");
  } catch (e) { showErr("Roll failed: " + e.message); }
}

$("again").onclick = getFortune;
$("roll").onclick = roll;
getFortune();
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "PocketOracle/1.0"

    def _send(self, status, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif path == "/api/health":
            self._json(200, {"status": "ok", "uptime_s": round(time.time() - STARTED, 1)})
        elif path == "/api/fortune":
            self._json(200, {"fortune": random.choice(FORTUNES),
                             "lucky_number": random.randint(1, 99)})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/roll":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            sides = int(payload.get("sides", 6))
            count = int(payload.get("count", 2))
        except (ValueError, TypeError, json.JSONDecodeError):
            return self._json(400, {"error": "body must be JSON with integer sides and count"})
        if not (2 <= sides <= 100) or not (1 <= count <= 10):
            return self._json(400, {"error": "sides must be 2-100, count 1-10"})
        rolls = [random.randint(1, sides) for _ in range(count)]
        self._json(200, {"sides": sides, "count": count, "rolls": rolls, "total": sum(rolls)})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    print(f"Pocket Oracle on http://{HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
