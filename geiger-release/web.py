# CTW GEIGER SCOPE SCIENTIFIC USE LICENSE, Version 1.0
# Copyright (c) 2026 Christopher T. Williams. All rights reserved.
#
# 1. SCOPE. "Software" means the source code, pages, scripts and documentation
# in this package that the copyright holder owns. "Licensor" means Christopher
# T. Williams. Third-party libraries, fonts, sounds and images are excluded and
# remain under their owners' terms.
#
# 2. ACCEPTANCE. Using, copying, modifying or distributing the Software means
# you accept this License. Without acceptance you have no right to do so.
#
# 3. PERMITTED USE. Licensor grants you a limited, non-exclusive, royalty-free,
# non-transferable, revocable license to use, copy and modify the Software
# solely for noncommercial scientific research, education and personal study.
#
# 4. COMMERCIAL USE PROHIBITED. No commercial use is permitted without the
# Licensor's prior written consent, signed by the Licensor. Commercial use
# includes selling, renting, sublicensing or hosting the Software for a fee;
# including it in a product or paid service; using it in paid consulting,
# testing, monitoring or investigation; and any use by or for a for-profit
# organization in the course of its business.
#
# 5. REDISTRIBUTION. You may share copies, modified or not, only free of
# charge, only under this License, and only if every copy keeps this full
# License text, all copyright notices and the file headers. You may not remove,
# alter or relicense them.
#
# 6. MODIFICATIONS. Modified files must state prominently who changed them,
# when, and what was changed. Modified versions must not be presented as the
# original or as endorsed by the Licensor.
#
# 7. ATTRIBUTION. Publications, presentations, datasets and reports that rely
# on the Software must credit "CTW Geiger Scope, Christopher T. Williams" and
# state the version used and any modifications. Your own measurement data and
# results remain yours.
#
# 8. RESERVATION OF RIGHTS. All rights not expressly granted are reserved. No
# trademark license is granted, and no patent license is granted by
# implication, estoppel or otherwise.
#
# 9. NOT A CERTIFIED INSTRUMENT. The Software is research software. It is not
# certified for radiation protection, safety, medical, regulatory or
# evidentiary use. Do not rely on it to protect life, health or property. You
# are responsible for calibration and for validating all results.
#
# 10. NO WARRANTY. THE SOFTWARE IS PROVIDED "AS IS" AND "AS AVAILABLE",
# WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE, ACCURACY AND NONINFRINGEMENT.
#
# 11. LIMITATION OF LIABILITY. TO THE MAXIMUM EXTENT PERMITTED BY LAW, THE
# LICENSOR IS NOT LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
# CONSEQUENTIAL OR PUNITIVE DAMAGES, OR FOR LOSS OF DATA, PROFIT OR USE,
# ARISING FROM THE SOFTWARE OR THIS LICENSE, UNDER ANY THEORY.
#
# 12. TERMINATION. Your rights end automatically if you breach this License.
# You must then stop using the Software and destroy your copies. Sections 4 and
# 8 through 14 survive termination.
#
# 13. ENFORCEMENT AND LAW. Breach may cause irreparable harm, and the Licensor
# may seek injunctive relief in addition to other remedies. California law
# governs, without regard to conflict of law rules. Where jurisdiction allows,
# disputes are heard in the state or federal courts serving Riverside County,
# California.
#
# 14. GENERAL. If any provision is unenforceable, the rest remains in effect.
# Failure to enforce a provision does not waive it. This is the entire license
# for the Software.
#
# Requests for written consent: https://github.com/xxxDEV1xxx

import asyncio, json, mimetypes, os, sys, threading, types
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlsplit

sys.stdout.reconfigure(errors="replace")
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
os.makedirs(os.path.join(DATA, "sig_master"), exist_ok=True)
ROUTES, LOCK = {}, threading.Lock()

class App:
    def _reg(self, method, path):
        def add(fn):
            ROUTES[method, path] = fn
            return fn
        return add
    def get(self, path): return self._reg("GET", path)
    def post(self, path): return self._reg("POST", path)

class Reply:
    def __init__(self, body, headers=None, media_type="text/html"):
        self.body, self.headers, self.type = body.encode(), headers or {}, media_type

class Request:
    def __init__(self, raw): self.raw = raw
    async def json(self): return json.loads(self.raw)

fa, fr = types.ModuleType("fastapi"), types.ModuleType("fastapi.responses")
fa.Request, fr.HTMLResponse, fr.PlainTextResponse = Request, Reply, Reply
sys.modules.update({"fastapi": fa, "fastapi.responses": fr})
with open(os.path.join(ROOT, "ledger.py"), encoding="utf-8") as src:
    exec(compile(src.read(), "ledger.py", "exec"), {"app": App(), "DATA_DIR": DATA})

def find(path):
    if path in ("/", "/geiger"): return os.path.join(ROOT, "geiger.html")
    if path.startswith("/static/"):
        full = os.path.realpath(os.path.join(ROOT, path[1:]))
        return full if full.startswith(os.path.realpath(os.path.join(ROOT, "static")) + os.sep) else None
    name = os.path.basename(path)
    if path == "/downloads/fs5000_serial.py": return os.path.join(ROOT, name)
    audio = os.path.join(ROOT, "audio")
    hit = [n for n in os.listdir(audio) if n.lower() == name.lower()]
    return os.path.join(audio, hit[0]) if hit else None

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype, headers=None):
        self.send_response(code)
        for k, v in {"Content-Type": ctype, "Content-Length": str(len(body)), **(headers or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)
    def run(self, method):
        path = unquote(urlsplit(self.path).path)
        fn = ROUTES.get((method, path))
        if fn:
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            with LOCK:
                out = asyncio.run(fn(Request(raw)) if method == "POST" else fn())
            if isinstance(out, Reply): return self.send(200, out.body, out.type, out.headers)
            return self.send(200, json.dumps(out).encode(), "application/json")
        full = find(path) if method == "GET" else None
        if not full or not os.path.isfile(full): return self.send(404, b"not found", "text/plain")
        with open(full, "rb") as fh:
            self.send(200, fh.read(), mimetypes.guess_type(full)[0] or "application/octet-stream")
    def do_GET(self): self.run("GET")
    def do_POST(self): self.run("POST")

def start(host):
    port = int(os.environ.get("GEIGER_PORT", "8088"))
    server = ThreadingHTTPServer((host, port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[web] open http://{host}:{port}/")
