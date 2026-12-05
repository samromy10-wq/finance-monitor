# Early-careers monitor (UK finance)

Checks ~930 firms' own job boards on a 15-minute schedule and pushes a phone notification when a new
**spring week / insight programme, summer internship, off-cycle internship, industrial placement or
student event** appears in the UK.

It reads the employers' systems directly (Workday, Oracle, Oleeo/tal.net, Greenhouse, Lever,
SmartRecruiters, Ashby, Workable, iCIMS, Pinpoint, Teamtailor…) rather than waiting for a tracker to add
a listing by hand. Example: Piper Sandler's 2027 Spring Week was live on Workday at 00:15 on 1 Dec while
Trackr still showed "SOON / TBC".

## Files

| File | What it is |
|---|---|
| `OPEN_NOW.md` | Every matching UK posting, with **OPEN / UNVERIFIED** status and last-verified time, plus postings closed in the last 7 days. |
| `STATUS.md` | Coverage by tier, run-time P50/P95/P99, gaps between runs, source success rate, failing and truncated sources. |
| `INVENTORY.csv` | One row per source (firm, ATS, URL, tier, status, last OK, postings). **Every coverage number comes from here.** |
| `firms.json` | The firm list and each firm's feed(s). Edit to add/remove firms. |
| `monitor.py` | The checker. |
| `state/` | Seen postings + statuses, per-source snapshot, health, run history. Committed after every run. |
| `tests/` | Labelled accuracy sets, location set, regression tests, fresh-runner persistence test, Workday recall check. |
| `tools/` | Scripts that built `firms.json` (Trackr UK Finance tracker, simplytk, manual research). |

## Setup

1. **Repo**: create it **public**. Scheduled Actions minutes are free and unlimited for public repos. On a
   private repo, a ~7-minute run every 15 minutes is ~670 runner-minutes/day, so GitHub's free 2,000
   minutes would last under 3 days.
2. **Alerts**: install **ntfy** (iOS/Android, free). Create your own topic name: long and random, e.g.
   30+ characters from a password manager. **A topic name works like a password**: anyone who knows it can
   read your alerts or send fake ones. Keep it only in the app and in the repo secret below. Never put it
   in files, issues or screenshots.
3. **Secrets** (repo → Settings → Secrets and variables → Actions):

| Name | Kind | Required | Meaning |
|---|---|---|---|
| `NTFY_TOPIC` | secret | yes | your ntfy topic |
| `HEALTHCHECK_URL` | secret | recommended | ping URL of a free healthchecks.io check (period 15 min, grace 30 min). It alerts you, by email or via its ntfy integration, if runs **stop arriving**: GitHub delaying or dropping schedules, or disabling the workflow. |
| `INCLUDE_GRADUATE` | variable | no | `1` to also alert on graduate schemes |
| `NTFY_SERVER` | variable | no | self-hosted ntfy server (lets you lock topics with access tokens) |

## What you'll receive

Every new posting is checked against its own vacancy record (location, country, eligibility):
- **CONFIRMED UK**: sent immediately.
- **NEEDS REVIEW** (location or eligibility unclear, or careers-page text): one low-priority digest every 3 hours.
- **REJECTED** (non-UK, postgraduate-only, experienced hire): not sent, but listed with its reason in OPEN_NOW.md.

- `🌱 Firm – Spring Week / Insight`: urgent priority. Other categories are high priority.
- `🔄 Re-opened: …`: a posting that had been CLOSED for 24h+ came back.
- 5+ postings from one firm at once are grouped into a single alert.
- `⚠️ Monitor degraded`: more than 25% of sources failed in a run (max once per 6h).
- `⚠️ Feed down: <key firm>`: a top firm's feed has failed for about an hour.
- `📊 Daily monitor check`: once a day, with open count, new in 24h and failing sources.
- `Monitor run failed`: the run itself crashed.

The Apply button only opens an https link from the employer's job feed, or, for scraped careers pages,
a link on the employer's own domain or a known job-board platform. Otherwise it opens the careers page.
Nothing is ever submitted automatically.

## How detection works and how well (see `tests/`)

- **Statuses**: a posting is OPEN when confirmed on its board in the latest check. It's UNVERIFIED when
  its source hasn't been checked successfully for longer than expected (60 min for the fast tier,
  135 min for the slow tier). It's CLOSED after 3 consecutive successful checks without it.
- **Tiers**: job-board feeds every run (~15 min). Plain careers pages and Workable every ~45 min, spread
  across 3 consecutive runs. Careers pages also need to show a posting on 2 consecutive checks before
  alerting. Key firms on the slow tier (no usable feed found): Deutsche Bank, UBS, HSBC, KKR,
  Millennium, D.E. Shaw. Goldman Sachs is on both tiers (Oracle feed plus its careers site).
- **Not monitorable**: sites behind bot protection are reported as **BLOCKED** in `STATUS.md` and
  `INVENTORY.csv`, and the monitor doesn't try to get around it. From this test environment that
  includes Citadel, Citadel Securities and SIG: check those firms yourself or via Trackr. Unlisted
  postings (reachable only by direct link, e.g. Optiver FutureFocus) can't be found by any board
  monitor.
- **Rule changes**: each source remembers which postings it listed last time. When the detection rules
  change, a posting that was already on that board but only now matches is added silently (one
  "🔧 Detection rules updated" notice). A posting that wasn't on the board before still alerts as normal,
  including in the run where the rules change. When the code that reads a type of board changes, that
  board's next read is a silent baseline.
- **Accuracy** (hand-labelled real postings): `python tests/eval_classifier.py tests/labelled_titles_heldout.jsonl --show`
- **Run the test suite**: `python -m pytest -q tests`. It also runs on GitHub on every code change.

## Adding a firm

```json
{"name": "Acme Capital", "sources": [{"type": "greenhouse", "token": "acmecapital"}]}
```

Types: `workday` (url), `greenhouse` (token), `lever` (company), `smartrecruiters` (company), `ashby` (org),
`workable` (account), `pinpoint`/`recruitee`/`bamboohr` (sub), `teamtailor` (url), `oracle` (host + site),
`oleeo` (tal.net job board url), `icims` (url), `page` (plain careers page), `browser` (careers page that
needs JavaScript). A new source is checked silently the first time (baseline).

## Running locally

```bash
pip install -r requirements.txt pytest && python -m playwright install chromium
python monitor.py --dry-run --only "Piper"
python -m pytest -q tests
```
