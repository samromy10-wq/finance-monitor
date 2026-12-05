"""Security audit: workflow permissions, pinned actions, secret handling, credential scan.
usage: python tests/audit_security.py   (exit 1 on any failure)"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
fails, notes = [], []

for wf in sorted((ROOT / ".github/workflows").glob("*.yml")):
    y = wf.read_text()
    if not re.search(r"^permissions:\s*(\{\}|\n\s+contents:\s*read)", y, re.M):
        fails.append(f"{wf.name}: top-level permissions must be '{{}}' or contents: read")
    perms = set(re.findall(r"^\s+(\w[\w-]*):\s*(write|read)\s*$", y, re.M))
    writes = {p for p, a in perms if a == "write"}
    if writes - {"contents"}:
        fails.append(f"{wf.name}: unexpected write permissions {writes - {'contents'}}")
    for use in re.findall(r"uses:\s*([^\s#]+)", y):
        if not re.search(r"@[0-9a-f]{40}$", use):
            fails.append(f"{wf.name}: action not pinned to a full commit SHA: {use}")
    if re.search(r"echo[^\n]*\$\{\{\s*secrets\.", y):
        fails.append(f"{wf.name}: a secret is echoed to the log")
    if "pull_request_target" in y:
        fails.append(f"{wf.name}: pull_request_target is not allowed")
    secrets = sorted(set(re.findall(r"secrets\.(\w+)", y)))
    notes.append(f"{wf.name}: permissions {sorted(perms) or '{}'}; secrets used: {secrets or 'none'}")

def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:          # a failed git command must fail the audit, not silently scan nothing
        print(f"FAIL\n  git {' '.join(args)} exited {r.returncode}: {r.stderr.strip()[:200]}")
        sys.exit(1)
    return r.stdout


tracked = git("ls-files").split()
if not tracked:
    print("FAIL\n  git ls-files returned no files (not a git checkout?), nothing was audited")
    sys.exit(1)
PATTERNS = {
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{30,}", "AWS key": r"AKIA[0-9A-Z]{16}", "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "Slack token": r"xox[baprs]-[A-Za-z0-9-]{10,}", "old-style ntfy topic": r"\bfm-[a-z0-9]{20,}\b",
    "ntfy URL with topic": r"ntfy\.sh/[A-Za-z0-9_-]{12,}", "healthchecks ping URL": r"hc-ping\.com/[0-9a-f-]{20,}",
    "email address": r"[A-Za-z0-9._%+-]+@(gmail|outlook|hotmail|yahoo)\.com",
}
for f in tracked:
    p = ROOT / f
    if not p.is_file() or p.stat().st_size > 5_000_000:
        continue
    text = p.read_text(errors="ignore")
    for name, rx in PATTERNS.items():
        if f.endswith("audit_security.py"):
            continue
        if re.search(rx, text):
            fails.append(f"{f}: contains {name}")
hist = git("log", "-p", "--all")
for name in ("old-style ntfy topic", "ntfy URL with topic", "healthchecks ping URL", "GitHub token", "private key"):
    if re.search(PATTERNS[name], hist):
        fails.append(f"git history contains {name}")
src = (ROOT / "monitor.py").read_text()
if re.search(r"print\([^)\n]*(\{NTFY_TOPIC|\{HEALTHCHECK_URL|[(,]\s*(NTFY_TOPIC|HEALTHCHECK_URL)\s*[),])", src):
    fails.append("monitor.py prints a secret")

print("\n".join(notes))
print(f"tracked files scanned: {len(tracked)}; git history scanned ({hist.count(chr(10)+'commit ') + hist.startswith('commit ')} commits)")
print("FAIL\n  " + "\n  ".join(fails) if fails else "PASS: no findings")
sys.exit(1 if fails else 0)
