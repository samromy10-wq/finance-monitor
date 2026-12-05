"""State must survive independent GitHub runner executions.

Each run happens in a brand-new clone of a git remote (like a fresh Actions runner), then commits
and pushes state exactly as the workflow does. Alerts are captured by a local fake ntfy server.
"""
import http.server, json, os, shutil, subprocess, sys, threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class Capture(http.server.BaseHTTPRequestHandler):
    sent = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        Capture.sent.append({"title": self.headers.get("Title", "").encode("latin-1").decode("utf-8"), "body": body,
                             "click": self.headers.get("Click", "")})
        self.send_response(200); self.end_headers()

    def do_GET(self):                         # employer job pages: everything under /gone/ has been removed
        self.send_response(404 if "/gone/" in self.path else 200); self.end_headers()
        self.wfile.write(b"")

    def log_message(self, *a):
        pass


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_state_survives_fresh_runners(tmp_path):
    srv = http.server.HTTPServer(("127.0.0.1", 0), Capture)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    feed = tmp_path / "feed.json"
    feed2 = tmp_path / "feed2.json"          # a second channel for the same firm (duplicate handling)
    feed2.write_text("[]")
    remote = tmp_path / "remote.git"
    git("init", "--bare", "-q", "-b", "main", str(remote), cwd=tmp_path)
    seed = tmp_path / "seed"; seed.mkdir()
    shutil.copy(REPO / "monitor.py", seed)
    (seed / "firms.json").write_text(json.dumps([{"name": "Test Bank", "careers": "https://test-bank.example/careers",
                                                  "sources": [{"type": "file", "path": str(feed)},
                                                              {"type": "file", "path": str(feed2)}]}]))
    git("init", "-q", "-b", "main", cwd=seed)
    git("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A", cwd=seed)
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "seed", cwd=seed)
    git("remote", "add", "origin", str(remote), cwd=seed); git("push", "-q", "origin", "main", cwd=seed)

    env = dict(os.environ, NTFY_TOPIC="test-topic", NTFY_SERVER=f"http://127.0.0.1:{srv.server_port}",
               DAILY_DIGEST="0", REOPEN_AFTER_HOURS="0")
    runs = [0]

    def run(postings):
        feed.write_text(json.dumps(postings))
        runs[0] += 1
        clone = tmp_path / f"runner{runs[0]}"
        git("clone", "-q", str(remote), str(clone), cwd=tmp_path)          # fresh runner every time
        Capture.sent.clear()
        r = subprocess.run([sys.executable, "monitor.py", "--no-browser", "--workers", "2"], cwd=clone, env=env,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for args in (["add", "state", "OPEN_NOW.md", "STATUS.md", "INVENTORY.csv"],
                     ["-c", "user.email=b@b", "-c", "user.name=bot", "commit", "-qm", "state"], ["push", "-q"]):
            git(*args, cwd=clone)
        seen = json.loads((clone / "state" / "seen.json").read_text())
        return list(Capture.sent), seen

    A = {"id": "1", "title": "2027 Spring Week - London", "location": "London", "url": "https://test-bank.example/1"}
    B = {"id": "2", "title": "2027 Summer Internship", "location": "London", "url": "https://test-bank.example/2"}
    C = {"id": "3", "title": "2027 Off-Cycle Internship", "location": "London", "url": "https://test-bank.example/3"}
    NY = {"id": "4", "title": "2027 Summer Analyst", "location": "New York, NY", "url": "https://test-bank.example/4"}
    STAFF = {"id": "5", "title": "Placement Consultant", "location": "London", "url": "https://test-bank.example/5"}

    sent, seen = run([A, B]);                assert sent == [], "first run must be a silent baseline"
    # the same posting appearing through the firm's second channel (different id) must not alert again
    feed2.write_text(json.dumps([dict(A, id="dup-a", url="https://test-bank.example/a-copy")]))
    sent, seen = run([A, B]);                assert sent == [], f"duplicate across channels alerted: {sent}"
    sent, seen = run([A, B, C, NY, STAFF])
    assert len(sent) == 1 and "Off-Cycle" in sent[0]["title"] and sent[0]["click"] == C["url"], sent
    sent, seen = run([A, B, C]);             assert sent == [], "no duplicate alert on a fresh runner"
    # C's link is unreachable: being off the board, however long, must NEVER close it - only UNVERIFIED
    for i in range(6):
        sent, seen = run([A, B]);            assert sent == []
    rec = [v for k, v in seen["items"].items() if k.endswith(":3")][0]
    assert rec["status"] == "UNVERIFIED" and rec["history"][-1]["evidence"]["link_check"] == "error", rec
    # D's own page returns 404 (verified removal): CLOSED after 3 complete-scan misses, with evidence + history
    D = {"id": "6", "title": "2027 Industrial Placement", "location": "London", "url": f"{base}/gone/6"}
    sent, seen = run([A, B, D]);             assert len(sent) == 1
    for i in range(3):
        sent, seen = run([A, B]);            assert sent == []
    rec = [v for k, v in seen["items"].items() if k.endswith(":6")][0]
    assert rec["status"] == "CLOSED" and rec["history"][-1]["evidence"]["link_check"] == "gone", rec
    assert [h["to"] for h in rec["history"]] == ["OPEN", "CLOSED"], rec["history"]
    sent, seen = run([A, B, C, D])
    assert len(sent) == 1 and sent[0]["title"].startswith("🔄 Re-opened"), sent
    assert [v for k, v in seen["items"].items() if k.endswith(":6")][0]["status"] == "OPEN"
    assert [v for k, v in seen["items"].items() if k.endswith(":3")][0]["status"] == "OPEN"   # C back without alert

    # Detection rules change: an already-open posting that only now matches must NOT be alerted as new
    Z = {"id": "9", "title": "Zebra Programme 2027", "location": "London", "url": "https://test-bank.example/9"}
    sent, seen = run([A, B, C, D, Z]);       assert sent == []          # not a programme under current rules
    dev = tmp_path / "dev"
    git("clone", "-q", str(remote), str(dev), cwd=tmp_path)
    src = (dev / "monitor.py").read_text().replace('r"futurefocus|', 'r"zebra programme|futurefocus|')
    assert src != (dev / "monitor.py").read_text()
    (dev / "monitor.py").write_text(src)
    for args in (["add", "monitor.py"], ["-c", "user.email=d@d", "-c", "user.name=dev", "commit", "-qm", "rules"],
                 ["push", "-q"]):
        git(*args, cwd=dev)
    sent, seen = run([A, B, C, D, Z])
    assert len(sent) == 1 and "Detection rules updated" in sent[0]["title"], sent
    assert [v for k, v in seen["items"].items() if k.endswith(":9")][0]["baseline"] is True
    sent, seen = run([A, B, C, D, Z]);       assert sent == []

    # Second rules change ("giraffe week"). In that same run a genuinely NEW matching posting must still alert
    # (review bug: the old global "rules changed" switch silenced every new posting for one run). feed2 is
    # unreadable during that run, like a slow-tier source that isn't due, and it already lists a Giraffe posting
    # that only matches under the new rule: when it is read later, that posting must be added silently.
    G1 = {"id": "g1", "title": "Giraffe Week London", "location": "London", "url": "https://test-bank.example/g1"}
    G2 = {"id": "g2", "title": "Giraffe Week 2028", "location": "London", "url": "https://test-bank.example/g2"}
    G3 = {"id": "g3", "title": "Giraffe Week Autumn", "location": "London", "url": "https://test-bank.example/g3"}
    feed2.write_text(json.dumps([G3]))
    sent, seen = run([A, B, C, D, Z, G1]);   assert sent == []          # old rules: no Giraffe posting matches
    feed2.write_text("{not json")
    git("pull", "-q", cwd=dev)
    src2 = (dev / "monitor.py").read_text().replace('r"zebra programme|', 'r"zebra programme|giraffe week|')
    assert src2 != (dev / "monitor.py").read_text()
    (dev / "monitor.py").write_text(src2)
    git("add", "monitor.py", cwd=dev)
    git("-c", "user.email=d@d", "-c", "user.name=dev", "commit", "-qm", "rules 2", cwd=dev)
    git("push", "-q", cwd=dev)
    sent, seen = run([A, B, C, D, Z, G1, G2])
    titles = [m["title"] for m in sent]
    texts = [m["title"] + " " + m["body"] for m in sent]
    assert any("Detection rules updated" in t for t in titles), titles
    assert any("Giraffe Week 2028" in t for t in texts), f"new posting silenced by the rules change: {titles}"
    assert not any("Giraffe Week London" in t for t in texts), texts
    assert [v for k, v in seen["items"].items() if k.endswith(":g1")][0]["baseline"] is True
    feed2.write_text(json.dumps([G3]))                     # the skipped source is read again a run later
    sent, seen = run([A, B, C, D, Z, G1, G2])
    assert not any("Giraffe Week Autumn" in m["body"] for m in sent), [m["title"] for m in sent]
    assert [v for k, v in seen["items"].items() if k.endswith(":g3")][0]["baseline"] is True
    sent, seen = run([A, B, C, D, Z, G1, G2]);   assert sent == []

    # A REJECTED posting (e.g. New York "Summer Analyst") must not suppress a new London posting of the same title
    git("pull", "-q", cwd=dev)
    st = json.loads((dev / "state" / "seen.json").read_text())
    st["items"]["file:x:ny"] = {"firm": "Test Bank", "title": "2027 Summer Analyst", "url": "https://test-bank.example/ny",
                                "location": "New York", "cat": "summer", "src": "x", "status": "OPEN",
                                "decision": "REJECTED", "first_seen": "2026-01-01T00:00:00+00:00", "history": []}
    (dev / "state" / "seen.json").write_text(json.dumps(st))
    git("add", "state", cwd=dev)
    git("-c", "user.email=d@d", "-c", "user.name=dev", "commit", "-qm", "inject", cwd=dev)
    git("push", "-q", cwd=dev)
    LDN = {"id": "11", "title": "2027 Summer Analyst", "location": "London", "url": "https://test-bank.example/11"}
    sent, seen = run([A, B, C, D, Z, G1, G2, G3, LDN])
    assert len(sent) == 1 and "Summer Analyst" in sent[0]["body"], [m["title"] for m in sent]
    srv.shutdown()
