"""Failure behaviour: rate limits, server errors, timeouts, partial scans, dead/live links, crashes.

A fake employer board (HTTP) is controlled per run; alerts and healthcheck pings are captured.
Every run happens in a fresh git clone, committing state like the GitHub workflow.
"""
import http.server, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class Server(http.server.ThreadingHTTPServer):
    mode = "ok"
    feed = []
    partial = False
    alerts, pings = [], []


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="application/json", headers=()):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        srv = self.server
        if self.path == "/feed":
            if srv.mode == "429":
                return self._send(429, b"slow down", headers=[("Retry-After", "1")])
            if srv.mode == "500":
                return self._send(500, b"oops")
            if srv.mode == "timeout":
                time.sleep(3); return self._send(200, b"[]")
            body = {"items": srv.feed, "partial": True} if srv.partial else srv.feed
            return self._send(200, json.dumps(body).encode())
        if self.path.startswith("/job/gone"):
            return self._send(404, b"not found", "text/html")
        if self.path.startswith("/job/live"):
            return self._send(200, b"<h1>2027 Summer Internship Programme London</h1>", "text/html")
        self._send(404)

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        if self.path.startswith("/hc"):
            self.server.pings.append(self.path)
        else:
            self.server.alerts.append(self.headers.get("Title", "").encode("latin-1").decode("utf-8"))
        self._send(200)


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_outages_and_closures(tmp_path):
    srv = Server(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    remote = tmp_path / "remote.git"
    git("init", "--bare", "-q", "-b", "main", str(remote), cwd=tmp_path)
    seed = tmp_path / "seed"; seed.mkdir()
    shutil.copy(REPO / "monitor.py", seed)
    (seed / "firms.json").write_text(json.dumps([{"name": "Test Bank", "sources": [{"type": "file", "path": f"{base}/feed"}]}]))
    git("init", "-q", "-b", "main", cwd=seed)
    for a in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "seed"],
              ["remote", "add", "origin", str(remote)], ["push", "-q", "origin", "main"]):
        git(*a, cwd=seed)
    env = dict(os.environ, NTFY_TOPIC="t", NTFY_SERVER=base, HEALTHCHECK_URL=f"{base}/hc", DAILY_DIGEST="0",
               RETRY_BASE_SECONDS="0.1", HTTP_TIMEOUT="1")
    n = [0]

    def run(mode="ok", feed=None, partial=False, break_config=False):
        srv.mode, srv.partial = mode, partial
        if feed is not None:
            srv.feed = feed
        n[0] += 1
        clone = tmp_path / f"r{n[0]}"
        git("clone", "-q", str(remote), str(clone), cwd=tmp_path)
        if break_config:
            (clone / "firms.json").write_text("{ this is not json")
        srv.alerts.clear(); srv.pings.clear()
        r = subprocess.run([sys.executable, "monitor.py", "--no-browser", "--workers", "1"], cwd=clone, env=env,
                           capture_output=True, text=True)
        if not break_config:
            assert r.returncode == 0, r.stdout + r.stderr
            for a in (["add", "state", "OPEN_NOW.md", "STATUS.md", "INVENTORY.csv"],
                      ["-c", "user.email=b@b", "-c", "user.name=b", "commit", "-qm", "s"], ["push", "-q"]):
                git(*a, cwd=clone)
        seen = json.loads((clone / "state/seen.json").read_text()) if (clone / "state/seen.json").exists() else {}
        return r, list(srv.alerts), list(srv.pings), seen

    A = {"id": "a", "title": "2027 Spring Week London", "location": "London", "url": f"{base}/job/a"}
    GONE = {"id": "g", "title": "2027 Off-Cycle Internship London", "location": "London", "url": f"{base}/job/gone"}
    LIVE = {"id": "l", "title": "2027 Summer Internship Programme London", "location": "London", "url": f"{base}/job/live"}
    status = lambda seen, i: [v for k, v in seen["items"].items() if k.endswith(":" + i)][0]

    _, alerts, pings, seen = run(feed=[A, GONE, LIVE])
    assert alerts == [] and pings[0] == "/hc/start" and pings[-1] == "/hc"          # baseline, watchdog pinged

    # 1) outages never count as misses and never close anything; degraded alert at most once per 6h
    degraded = 0
    for mode in ("429", "500", "timeout", "429"):
        r, alerts, pings, seen = run(mode=mode, feed=[A])
        degraded += sum("degraded" in a for a in alerts)
        assert all("degraded" in a for a in alerts), alerts
        for i in ("a", "g", "l"):
            assert status(seen, i)["status"] != "CLOSED" and status(seen, i).get("misses", 0) == 0
    assert degraded == 1
    # retries happened with backoff (Retry-After honoured): the run still finished
    h = json.loads((tmp_path / f"r{n[0]}" / "state/health.json").read_text())
    assert list(h.values())[0]["fails"] == 4

    # 2) partial / truncated scans never count as misses
    for _ in range(4):
        _, alerts, _, seen = run(feed=[A], partial=True)
        assert alerts == []
    assert status(seen, "g").get("misses", 0) == 0 and status(seen, "g")["status"] != "CLOSED"

    # 3) complete scans: after 3 misses the link is checked. Dead link -> CLOSED with evidence;
    #    live link (unlisted posting) -> kept UNVERIFIED, not closed.
    for _ in range(3):
        _, alerts, _, seen = run(feed=[A])
    g, l = status(seen, "g"), status(seen, "l")
    assert g["status"] == "CLOSED" and g["history"][-1]["evidence"]["link_check"] == "gone", g
    assert l["status"] == "UNVERIFIED" and l["history"][-1]["evidence"]["link_check"] == "alive", l
    assert status(seen, "a")["status"] == "OPEN"

    # 4) a crash pings the watchdog's /fail endpoint (and exits non-zero)
    r, _, pings, _ = run(break_config=True)
    assert r.returncode != 0 and "/hc/fail" in pings, (r.returncode, pings)
    # 5) recovery: the next run (fresh runner) starts from the last good state - nothing lost or re-alerted
    before = {k: v["status"] for k, v in seen["items"].items()}
    r, alerts, pings, seen2 = run(feed=[A])
    assert r.returncode == 0 and alerts == [] and pings[-1] == "/hc", (alerts, pings)
    assert {k: v["status"] for k, v in seen2["items"].items()} == before
    srv.shutdown()
