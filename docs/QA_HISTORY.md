# QA report (1 Dec 2026)

Round 2 (response to the second review) is first; round 1 follows below it.

## Round 2: response to the second review

### Priority 1: independent accuracy test (blind set 2, the certification set)

- **525 postings, 159 employers**, none used in any earlier labelled set (dev, held-out or blind set 1),
  labelled **before** running the classifier, evaluated **once**: `tests/eval_blind_e2e.py tests/labelled_blind2_e2e.jsonl`.
  First-pass output is saved verbatim in `tests/blind2_first_pass_results.json`.
- Stratification was limited by the finite employer universe. After excluding employers already used,
  few Greenhouse, Oracle and Oleeo employers remained, so it's 232 Workday, 40 Greenhouse, 8 Oracle,
  8 Oleeo, 47 other ATS, and 190 **raw** careers-page texts (every link and heading on the page, not just
  what the monitor kept).
- One annotator (no independent second review), so disputed cases are flagged below.

| Stage | TP | FP | FN | TN | Precision | Recall | F1 | FPR | FNR |
|---|---|---|---|---|---|---|---|---|---|
| 1. Programme detection | 65 | 2 | 9 | 449 | 97.0% | 87.8% | 92.2% | 0.4% | 12.2% |
| 3. **End-to-end alert** (programme AND UK-or-unclear AND undergrad-or-unclear) | 11 | 5 | 0 | 509 | **68.8%** | **100%** | 81.5% | 1.0% | 0.0% |

Stage 2, location (programmes only; rows = truth, columns = predicted):

| | UK | non-UK | unclear |
|---|---|---|---|
| **UK** | 8 | 0 | 0 |
| **non-UK** | 0 | 58 | 3 |
| **unclear** | 0 | 0 | 5 |

How to read this:
- **Recall: no alert-worthy posting was missed (11/11).** All 9 stage-1 misses are deliberate exclusions
  (MBA, US "Summer Associate", French "Stage" in France), none alert-worthy.
- **Precision is the weakness, and it sits in one place.** Alerts the monitor labels UK: **8/8 correct**.
  Alerts labelled "⚠️ check location": **3/8 relevant**. Those 5 false alerts are 3 postings whose board
  gives no location (2 Rothschild Paris Oleeo rows, 1 DBS "2 Locations"), 1 Master's-only internship and
  1 careers-page heading. In production, Workday "N Locations" postings get a detail lookup before alerting,
  which this offline test skips, so the DBS case would likely be resolved.
- **Small numbers**: 11 positives, so the 95% interval on recall is wide (roughly 72–100%). This is not
  proof of ≥95% recall in general.

### Blind set 1 (536 postings, 192 employers): first pass, then used for fixes

| | Precision | Recall | F1 |
|---|---|---|---|
| First pass, end-to-end | 61.3% | 100% | 76.0% |
| ↳ careers pages (first pass) | 50.0% | 100% | 66.7% |
| After fixes (no longer independent) | 94.7% | 98.6% | 96.6% |

The first pass exposed that the round-1 branded-programme patterns ("Discover X", "Women in X") matched
marketing text on careers pages. Fix: those patterns now apply only to job-board titles; careers pages use
a strict mode. Language markers (French/German title conventions) now imply non-UK, and pre-university
schemes are excluded.

### Priority 2: end-to-end eligibility
- The end-to-end tables above *are* the combined classification, location and eligibility test.
- Eligibility is never used to drop a posting. Alerts carry a hint ("First-year students", "Graduating 2028",
  "May be aimed at Master's students – check", "Diversity programme – check eligibility").

### Priority 3: closure rule (`tests/test_outages.py`)
- Misses count **only on successful AND complete scans**: failed, skipped, truncated and partially failed
  scans never count.
- After 3 misses the posting's own link is checked. 404/410 or a "closed" page means **CLOSED** with
  evidence stored. A live link with the title still showing means kept **UNVERIFIED** (e.g. unlisted
  postings). Unreachable means retried, and closed only after 6 complete-scan misses, with evidence.

### Priority 4: per-ATS validation
- Per-ATS metrics are in the tables printed by `tests/eval_blind_e2e.py`.
- Full crawl vs search on 5 Workday boards: 0 missed (Citi's board is capped by Workday at 2,000 listings,
  so for Citi it's a full crawl of the visible listing only).
- Each source's method is in `INVENTORY.csv` (`coverage_method`: full API listing / keyword search, not
  an exhaustive crawl / single careers page).
- Oleeo and Greenhouse IDs are stable across fetches (Morgan Stanley 56/56, Jane Street 218/218).
- Cross-channel duplicates are de-duplicated (tested).

### Priority 5: independent failure monitoring
- healthchecks.io dead-man's switch: pings /start, success and /fail (tested against a fake endpoint,
  including a crash). It must be **configured** at deployment; it's listed as a launch step, not optional.
- `watchdog.yml`: an hourly GitHub workflow that alerts if the last run is over 40 min old. It's a second
  layer only, since it can't see a GitHub-wide outage.
- Exponential backoff with jitter on 429/5xx/timeouts, honouring Retry-After. Tested: 429, 500 and timeout
  produce no closures, no misses and exactly one degraded alert.

### Priority 6: alert content
Each alert shows firm, programme, location (or "⚠️ location unclear – check"), category, eligibility hint,
detected time and source, "Deadline: see posting" (board listings don't publish deadlines), the verified
link domain, and the reason for the alert. Priority: spring weeks urgent; internships and placements high;
events default.

### Priority 7: security (evidence)
- Topic rotation is the **user's** action: create a new topic and store it only in the `NTFY_TOPIC`
  secret. The repo and git history were scanned: no topic, email or credentials.
- `permissions: {}` at top level; monitor job `contents: write`; tests and watchdog `contents: read`.
- Actions pinned to commit SHAs in all three workflows.
- Strict link allowlist: https only, and the link must be a known ATS platform or one of the firm's own
  domains from `firms.json`. Its redirect destination is checked too, otherwise it falls back to the board
  or careers page (tested).

### Still not done
- GitHub deployment, a 7-day continuous run and live alert accuracy: these need the repo.
- Location lookup from the posting page for "check location" Oleeo and careers-page items (the main
  precision gap above).
- Second-annotator review of labels. Deadline and eligibility extraction from posting pages.

---

## Round 1

Everything below is reproducible from this repo (`python -m pytest -q tests` plus the scripts named).
Numbers come from runs in the build container on 1 Dec 2026. **The GitHub deployment has not run yet**;
see "Still open".

## Priority 1: launch requirements

| Requirement | Status | Evidence |
|---|---|---|
| Detection accuracy ≥98% precision, ≥95% recall | **Met on all three benchmarks** (see below) | `tests/eval_classifier.py`, `tests/eval_trackr_recall.py`, `tests/test_quality.py` |
| Stale listings | **Done**: OPEN / UNVERIFIED / CLOSED with last-verified time; closed after 3 consecutive successful checks without the posting; "re-opened" alert after 24h+ closed | `OPEN_NOW.md`, `state/seen.json`, persistence test |
| Workday pagination | **Fixed (a real bug)**: Workday reports `total` only on page 1, so paging stopped after page 1. Now pages adaptively (up to 10 pages per search), stops on repeats, and flags `TRUNCATED` in STATUS.md if the cap is hit | `tests/workday_recall_check.py`: full crawl vs search on Barclays, Citi, Lloyds, Piper Sandler, Blackstone gives **0 missed** |
| UK location validation | **Done**: 160 hand-labelled real location strings | UK/ambiguous kept **66/66 (100%)**; foreign dropped **93/94 (98.9%)** |
| Notification security | **Done**: see Security | workflow files, `safe_click`, history scan |
| State persistence across runners | **Proven**: every run in a fresh git clone, state committed exactly as the workflow does | `tests/test_state_persistence.py` |
| Reliability | **Done**: concurrency group plus local lock, per-source retry, crash alert, degraded alert (>25% of sources failing), key-firm-down alert, daily digest, healthchecks.io watchdog for missed or dropped runs | `monitor.py`, `.github/workflows/monitor.yml` |

## Detection accuracy

| Benchmark | What it measures | Before QA | Now |
|---|---|---|---|
| Dev set, 320 hand-labelled postings (stratified: risky keywords, random, scraped pages) | precision / recall | 77.7% / 95.8% | **100% / 100%** |
| Held-out set, 250 hand-labelled postings, labelled before evaluation | precision / recall | 97.8% / 94.7% (first pass, after dev tuning) | **99.0% / 100%** |
| Trackr's own programme names (852 third-party-labelled positives; Spring, Summer, Off-cycle, Placement, Events tabs) | recall | 89.1% (**spring weeks 70.5%**) | **98.5%** (spring 95.9%) |
| Trackr Graduate tab (545 names, should *not* match) | false-match rate | n/a | 2.9% raw; most are internships Trackr filed under Graduate (~0.4% genuine) |

Caveats, stated plainly:
- The held-out "now" figure is measured after fixing the patterns that held-out set exposed (French
  "Stage" internships, story headings), so it is no longer a pure held-out number. The clean
  first-pass figure is 97.8% / 94.7%. Fresh held-out sets should be added over time.
- Labels were made by one annotator, not independently double-checked. The one held-out "false
  alert" left (Roland Berger "Be Inspired – Female Mentorship Program") is arguably mislabelled.
- The Trackr benchmark exposed the biggest weakness, which the keyword-drawn samples had hidden:
  branded programmes ("Discover EY", "Explore HRT", "QT Connect", "Spring Into Banking", "Women in
  Trading", "PIMCO Prep"). New brands will keep appearing, so this needs re-measuring each cycle.

## End-to-end coverage against Trackr (current cycle, Sep–Nov 2026 openings)

`tests/trackr_current_cycle_check.py`: of 25 programmes, 2 had been taken down since the snapshot.
Of the remaining **23**, the monitor has **19 (83%)**, up from 11/25 before this QA phase. The 4 it
cannot have:

| Firm | Why |
|---|---|
| Optiver FutureFocus | unlisted posting: exists by direct link, absent from Optiver's public board |
| Susquehanna (SIG) | bot protection (403); not bypassed by design |
| D.E. Shaw Insight Programme | lives on a programme page outside the job listing |
| Bending Spoons First Venture | standalone microsite with no listing |

## Coverage inventory (`INVENTORY.csv`, one row per source, from the last run)

- 933 firms, 1,007 sources. Firms by fastest tier: **443 fast (~10 min) + 472 slow (~30 min) + 18 with no source = 933**.
- Source status: OK 963 · FAILING 27 · **BLOCKED 14** (bot protection: e.g. Citadel, SIG, Bloomberg, NatWest, Neuberger Berman, Raymond James) · DISABLED 8 (dead links, reason recorded) · TRUNCATED 3 (giant non-finance boards) · NO SOURCE 14.
- Key firms on the slow tier only: Deutsche Bank, UBS, HSBC, KKR, Millennium, D.E. Shaw.
- Explanation of earlier report numbers: 935 → 933 firms (Trackr's own blog and one media site were removed); 1,071 → 926 matching postings (generic headings, staff roles and US MBA roles are no longer counted).

## Performance (4 sequential runs, build container, 8 browser workers)

- Baseline (all sources): 460s. Normal runs: 369s, 399s, 400s → P50 399s, P95 460s.
- On GitHub, add ~1–1.5 min for installing Chromium. That's ~7–8 min per run on a 10-minute schedule:
  workable, but with thin headroom. The concurrency group queues overlapping runs instead of running
  them twice. P50/P95/P99 and gaps between runs are reported live in STATUS.md.
- Runner minutes: public repo, unlimited. A private repo would use ~720 min/day and exhaust the free
  2,000 minutes in <3 days. (The earlier "~4 days" was wrong.)

## Security

- ntfy topic: the topic shown in the earlier report must not be used. The user creates a new long random
  topic and stores it only in the `NTFY_TOPIC` secret and the phone app. The repo and full git history
  were scanned: no topic, email or credentials are present.
- Workflow permissions: `permissions: {}` at top level; the monitor job gets `contents: write`, the test
  job `contents: read`.
- Third-party Actions pinned to full commit SHAs (checkout v7.0.1, setup-python v7.1.0).
- Apply button: links from job-board feeds must be https. Links scraped from careers pages must be on the
  employer's own domain or a known ATS, otherwise the careers page is used. Nothing is ever submitted
  automatically. (Tested.)
- Bot protection is detected and reported as BLOCKED, never circumvented.

## Bugs found during this QA phase

1. Workday pagination stopped after page 1 of every search (missed Citi IB FIG Summer Analyst London).
2. Spring-week recall on branded programmes was 70.5%.
3. A detection-rule change made 30 already-open postings alert as "new". Rule changes are now
   fingerprinted, and newly matching postings are added silently with one notice (tested).
4. Two overlapping runs could write state concurrently. Now there's a lock file plus the Actions concurrency group.
5. Workable rate-limit retries could stall a run for ~10 min. Workable now fails fast and retries next cycle.

## Still open (not claimed as done)

- **No GitHub run yet.** Whether Workday or Cloudflare-protected sites behave the same from GitHub's
  servers is unknown until deployed. The degraded alert fires if they don't.
- **7-day continuous run, daily health trend, missed-listing history**: instrumentation exists (STATUS.md,
  `state/runs.json`), but the 7 days haven't happened.
- **Not built**: deadline / eligibility / start-date extraction, configurable priority scoring by
  division, a web dashboard, deadline-change detection. Closure, reopening and URL changes are tracked.
- Notification delivery is tested against a local fake ntfy server and one live send to ntfy.sh, not
  long-term.

## Code review after deployment (5 confirmed bugs, all fixed with regression tests)

1. **Dedupe used REJECTED postings.** A rejected non-UK posting with the same title could suppress the
   alert for a new UK one. `known_titles` now excludes REJECTED (and CLOSED). Test:
   `test_state_persistence` ("2027 Summer Analyst" London after a rejected New York one). It fails on the
   old code.
2. **Rule changes were tracked globally.**
   - For one run, every genuinely new posting was silenced.
   - Slow-tier sources not due in that run later sent false "new" alerts.
   - The fingerprint also missed SPRING_CORE and SPRING_BRANDED.

   Each source now stores its rules fingerprint, its reader-code fingerprint and hashed ids of every
   posting it listed. A rule change silences only postings that were already on that board, and a reader
   change re-baselines only that kind of board. Test: second rules change with an unreadable source. It
   fails on the old behaviour.
3. **The Save state step could not fail.** It now exits 1 if all 4 push attempts fail.
4. **The audit had gaps.**
   - It held the old topic literal.
   - It ignored git errors.
   - It passed when `ls-files` was empty.
   - CI didn't run it.

   Now it uses a generic pattern, fails on any git error or empty `ls-files`, and scans full history
   including itself. It runs as its own CI step with full-depth checkout. The public repo was re-pushed as
   one squashed commit, so no history contains the old topic. Test: the audit fails outside a git checkout.
5. **Workday closure checks could stay pending forever.** A stored link with no `/job/` path stayed
   pending. It is now recorded as inconclusive, and pending checks are taken oldest first.

Operational fixes from the first GitHub run (142 of 183 Workday sources failed with "workday api errors"):
- Workday searches now run one at a time per board, with 250 ms gaps.
- 429 and 5xx responses are retried with backoff (1.5s, 3s, 6s).
- Error messages include the HTTP codes.
- Workable spacing went from 2s to 5s.
- Pre-existing regex typo fixed in the aggregator finance filter (`\\bquant\\b`, `tax\\b` never matched).
- First run on the new code hit the 20-minute job limit with no log output (buffered stdout), so no state
  was saved.
- Runs now have a 12-minute budget: the browser stage stops taking new sources after 9.5 minutes, and
  sources not reached are checked first next run.
- Rate-limited Workday boards are no longer retried immediately on a fresh page.
- Logs are unbuffered, with progress lines.
- The next run proved the cause from the logged codes: Workday answered **HTTP 429** on nearly every
  search from GitHub (9 of 87 boards reached OK), and retries made it worse. Changes:
  - no retry on 429; a board stops at its first 429;
  - run-wide circuit breaker: after 4 boards in a row hit 429, Workday stops for that run, and unchecked
    boards go first next run (ordered by last successful check);
  - Workday searches cut from 12 to 7. On a random sample of 20 boards they found 52/52 of the matching
    UK postings the 12 found, with 36% fewer requests. That is a small sample; the full recall check
    (`tests/workday_recall_check.py`) should be re-run.
- Exhaustive recall check with the 7 searches (crawls every posting on the board) found every matching
  UK programme:
  - Citi 5/5
  - Barclays 12/12
  - Houlihan Lokey Campus 8/8
  - Piper Sandler 0/0
- **Open problem: Workday from GitHub Actions.**
  - Run of 05 Dec 02:45 UTC: the breaker worked (run took 2 minutes, state saved), but Workday answered
    429 from the first board (0 of 10 boards OK).
  - Over the three GitHub runs: 40, then 9, then 0 boards OK.
  - From this test environment (also a datacenter IP) all 183 boards work at full speed. The limit
    applies to GitHub's shared runner IP ranges.
  - Workday coverage therefore needs a different host (e.g. a self-hosted runner or a small VM). Until
    then, Workday postings show as UNVERIFIED in OPEN_NOW.md, and new Workday postings will not alert.
