"""Retry/backoff timing, redirect chains vs the allowlist, overlapping runs, and the security audit."""
import http.server, json, os, subprocess, sys, threading, time
from pathlib import Path
import pytest, requests
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import monitor as m


class Flaky(http.server.ThreadingHTTPServer):
    plan, hits = [], []


class FH(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.server.hits.append(time.time())
        code, hdr = self.server.plan.pop(0) if self.server.plan else (200, {})
        self.send_response(code)
        for k, v in hdr.items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b"[]" if code == 200 else b"x")


@pytest.fixture
def flaky():
    srv = Flaky(("127.0.0.1", 0), FH); threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()


def test_backoff_retries_then_succeeds(flaky):
    flaky.plan, flaky.hits = [(503, {}), (500, {}), (200, {})], []
    src = {"type": "file", "path": f"http://127.0.0.1:{flaky.server_port}/feed"}
    t0 = time.time()
    assert m.fetch_with_backoff("x", src, attempts=3, base=0.2) == []
    gaps = [b - a for a, b in zip(flaky.hits, flaky.hits[1:])]
    assert len(flaky.hits) == 3 and gaps[0] >= 0.2 and gaps[1] >= 0.4, gaps      # exponential: 0.2s, then 0.4s (+jitter)


def test_backoff_honours_retry_after_and_gives_up(flaky):
    flaky.plan, flaky.hits = [(429, {"Retry-After": "1"}), (429, {"Retry-After": "1"}), (429, {})], []
    src = {"type": "file", "path": f"http://127.0.0.1:{flaky.server_port}/feed"}
    with pytest.raises(requests.HTTPError):
        m.fetch_with_backoff("x", src, attempts=3, base=0.05)
    assert len(flaky.hits) == 3 and flaky.hits[1] - flaky.hits[0] >= 1.0


def test_no_retry_on_permanent_errors(flaky):
    flaky.plan, flaky.hits = [(404, {})], []
    with pytest.raises(requests.HTTPError):
        m.fetch_with_backoff("x", {"type": "file", "path": f"http://127.0.0.1:{flaky.server_port}/feed"}, base=0.05)
    assert len(flaky.hits) == 1


class _R:
    def __init__(self, url, history=()):
        self.url, self.history = url, [type("H", (), {"url": h})() for h in history]


@pytest.mark.parametrize("chain,final,ok", [
    (["https://db.wd3.myworkdayjobs.com/a", "https://db.wd3.myworkdayjobs.com/b"], "https://careers.db.com/job/1", True),
    (["https://db.wd3.myworkdayjobs.com/a"], "https://evil.example.com/phish", False),            # bad final destination
    (["https://bit.ly/x", "https://careers.db.com/r"], "https://careers.db.com/job/1", False),        # bad intermediate hop
    (["http://careers.db.com/a"], "https://careers.db.com/job/1", False),                            # https downgrade
])
def test_redirect_chain_checked_hop_by_hop(monkeypatch, chain, final, ok):
    m.FIRM_DOMAINS["DB"] = {"db.com"}
    monkeypatch.setattr(m._session, "head", lambda url, **kw: _R(final, chain))
    it = {"firm": "DB", "url": "https://careers.db.com/job/1", "src": "browser:https://careers.db.com/students/"}
    assert (m.safe_click(it) == it["url"]) is ok


class SlowH(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        time.sleep(5); self.send_response(200); self.end_headers(); self.wfile.write(b"[]")


def test_overlapping_runs_are_refused(tmp_path):
    """Two runs on the same checkout at once: the second exits immediately and changes nothing."""
    import shutil
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SlowH)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    shutil.copy(HERE.parent / "monitor.py", tmp_path)
    (tmp_path / "firms.json").write_text(json.dumps([{"name": "T", "sources": [
        {"type": "file", "path": f"http://127.0.0.1:{srv.server_port}/slow"}]}]))
    env = dict(os.environ, HTTP_TIMEOUT="20")
    first = subprocess.Popen([sys.executable, "monitor.py", "--no-browser"], cwd=tmp_path, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(1.0)
    second = subprocess.run([sys.executable, "monitor.py", "--no-browser"], cwd=tmp_path, env=env, capture_output=True, text=True)
    first.wait(timeout=120)
    srv.shutdown()
    assert second.returncode != 0 and "another monitor run is in progress" in (second.stdout + second.stderr)
    assert first.returncode == 0


def test_security_audit_passes():
    r = subprocess.run([sys.executable, str(HERE / "audit_security.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_security_audit_fails_closed_outside_a_git_checkout(tmp_path):
    """Review bug: the audit used to report PASS after scanning nothing when git failed or listed no files."""
    import shutil
    (tmp_path / "tests").mkdir()
    shutil.copy(HERE / "audit_security.py", tmp_path / "tests")
    shutil.copytree(HERE.parent / ".github", tmp_path / ".github")
    r = subprocess.run([sys.executable, str(tmp_path / "tests" / "audit_security.py")], capture_output=True, text=True,
                       env={**__import__("os").environ, "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)})
    assert r.returncode == 1 and "FAIL" in r.stdout, r.stdout + r.stderr
