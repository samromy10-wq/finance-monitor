# QA report: final remediation (1 Dec 2026)

Scope: the final remediation brief (detection accuracy, eligibility verification, production
certification). No new features. Earlier rounds are in `docs/QA_HISTORY.md`.

**How to read the numbers.** Every evaluation was run once on its own data and the output saved
before any fix ("first pass"). Fixes made after seeing a dataset make later runs on that dataset
**development figures, not independent evidence**. Both are reported and labelled. 95% confidence
intervals are Wilson score intervals. All labels are by a single annotator (see Limitations).

## 1. Summary

| Question | Independent evidence (first pass) | After fixes (development only) |
|---|---|---|
| Are immediate alerts relevant? (production sample, n=200) | **94.4%** (117/124) [88.8–97.2%] | 96.7% (117/121) [91.8–98.7%] |
| Does it find open UK programmes? (third-party challenge set, verified-live individual postings) | **74.9%** (254/339) [70.1–79.2%] | 88.2% (300/340) [84.4–91.2%] |
| …at firms with a job-board feed (fast tier) | **87.3%** (254/291) [83.0–90.6%] | 92.6% (300/324) [89.2–95.0%] |
| …at firms on careers-page watching only (slow tier) | **0%** (0/48) [0–7.4%] | 0% (0/16) [0–19.4%] |
| Blind set 2, end-to-end | 11/11 found [74.1–100%]; precision 68.8% (11/16) [44.4–85.8%] | 9/9 confirmed alerts relevant [70.1–100%] |
| UK roles wrongly dropped by the location filter | **0** in 160 + 13 | 0 |

**Verdict.**
- **Precision**: immediate-alert precision is about 94–97%. The ≥98% target is **not demonstrated**: the
  lower confidence bound is about 89–92%.
- **Recall**: for firms with a job-board feed it's good (87% independent, 93% after fixes).
- **Slow tier**: careers-page watching (464 firms) **does not find individual postings**. This is the main
  outstanding limitation.

## 2. Priority 1: location and eligibility uncertainty

- **Vacancy lookup** for every new or re-opened posting, plus a backlog of 40 per run:
  - Greenhouse, SmartRecruiters and Oracle job APIs.
  - Workday's job API through the browser.
  - schema.org `JobPosting` data on the vacancy page.
  - Otherwise the page text.
- **Extracted**: location and country, undergraduate signals (penultimate, first year, "bachelor's",
  graduating 20xx), postgraduate-only signals (MBA, PhD, "enrolled in a master's or PhD program"),
  required years of experience, and whether the link is an individual vacancy or a careers-page heading.
- **Outcomes**:
  - **CONFIRMED UK**: immediate alert.
  - **NEEDS REVIEW**: low-priority digest every 3 hours, and listed in OPEN_NOW.md with the reason.
  - **REJECTED**: kept in state with its reason, listed for audit, never silently discarded.
- **Current state**: 671 confirmed, 191 needs review, 120 rejected, 57 not yet checked (backlog).
- **Rule drift**: postings still on their board that no longer match the rules are marked REJECTED
  ("no longer matches detection rules"), not closed and not left listed. Changes to detection rules
  **or to reader code** trigger one silent run plus a notice, so they can't produce false "new" alerts.
- Tests: `tests/test_decision.py` (including the "first year of the MBA program" trap).

### Location (hand-labelled real location strings, 160 + blind-set-2 programmes)

| | Predicted UK | Predicted non-UK | Predicted unclear |
|---|---|---|---|
| **Truly UK / unclear** (n=66) | kept | **0** | kept |
| **Truly non-UK** (n=94) | 1 kept as unclear | 93 | – |

- UK kept 66/66 [94.5–100%]; foreign dropped 93/94 [94.2–99.8%].
- Blind set 2 location matrix: UK 8→UK; non-UK 58→non-UK, 3→unclear; unclear 5→unclear; 0 UK dropped.
- Fixed after the production sample: US state and Canadian province prefixes ("AL - Birmingham",
  "CA-NS-HALIFAX") now count as foreign.

### Undergraduate eligibility
- Production sample REJECTED decisions: 1 of 21 was relevant (4.8%, first pass); 0 of 23 after fixes.
- Revised blind set 2: Capital One "Current Master's…" and DBS (Singapore) were correctly rejected.
- The challenge set shows 4–5 programmes rejected as postgraduate-only that simplytk lists as
  internships (e.g. Adobe Research Scientist intern). Some may genuinely be PhD roles. Unresolved, listed
  for second-labeller review.

## 3. Priority 2: independent testing

### 3a. Blind set 2 (525 postings, 159 employers disjoint from all development sets): preserved
First-pass output is saved verbatim: `tests/blind2_first_pass_results.json`. It has not been tuned against.

| Stage (first pass) | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Programme detection | 65 | 2 | 9 | 449 | 97.0% [89.8–99.2] | 87.8% [78.5–93.5] | 92.2% |
| End-to-end alert | 11 | 5 | 0 | 509 | 68.8% [44.4–85.8] | 100% [74.1–100] | 81.5% |

The 9 stage-1 misses are all deliberate exclusions (MBA, US Summer Associate, French "Stage").

**Revised** (live decision layer, `tests/eval_blind2_revised.py`, development figure): of the 16 alerts,
9 CONFIRMED (9/9 relevant), 4 NEEDS REVIEW, 3 REJECTED. 2 rejections are correct; the 3rd (Adobe) was
labelled "location unclear" but its vacancy record shows US locations only.

Blind set 1 (536 postings, 192 employers): first pass 61.3% precision [52.4–69.6] and 100% recall
[95.0–100] (`tests/blind_first_pass_results.json`). It was then used for tuning.

### 3b. Representative production-precision sample (`tests/eval_production.py`)
200 postings drawn uniformly from the monitor's state, decisions frozen at sampling, labelled with the
vacancy record visible.

| Decision (first pass) | n | Relevant | Rate [95% CI] |
|---|---|---|---|
| CONFIRMED (immediate alert) | 124 | 117 | **94.4%** [88.8–97.2] |
| NEEDS REVIEW (digest) | 55 | 26 | 47.3% [34.7–60.2] |
| REJECTED | 21 | 1 | 4.8% [0.8–22.7] |

- Immediate-alert view: TP 117, FP 7, relevant routed to review 26, relevant wrongly rejected 1, TN 49.
- CONFIRMED by source: Workday 58/61, Greenhouse 16/17, Oleeo 16/16, SmartRecruiters 9/9, Oracle 8/9,
  Ashby 5/5, careers pages 4/4, Pinpoint 0/2.
- The 7 false alerts: 2 postgraduate-only wordings, 3 foreign locations matching UK names, and 2
  "Academy" trainee schemes still in state from older rules. All three causes are fixed and the
  re-scored figure is 96.7% (development).
- Caveat: the population was "state, not CLOSED", which slightly over-represents postings the current
  rules no longer match (now handled by the rule-drift rejection).

### 3c. Positive-enriched challenge set (`tests/eval_challenge.py`, third-party labels)
- **Source**: simplytk's open UK student programmes (snapshot 1 Dec 2026; **never used for tuning**).
  750 listings, of which 536 at firms inside the 933-firm universe. The other 214 are at 103 firms
  outside it (mostly engineering, tech and consulting: AtkinsRéalis, Cambridge Consultants, Palantir…).
- 396 entries link to an individual posting (the primary measure); 140 link to a programme or search page.
- Every missed posting was checked for liveness (`tests/verify_challenge_liveness.py`): 85 live,
  24 gone, 33 unverifiable. Gone and unverifiable ones are excluded from the denominator.

| Verified-live individual postings | First pass (independent) | After fixes (development) |
|---|---|---|
| **All** | **254/339 = 74.9%** [70.1–79.2] | 300/340 = 88.2% [84.4–91.2] |
| Workday | 92/102 = 90.2% | 98/102 = 96.1% [90.3–98.5] |
| Oleeo | 58/58 = 100% [93.8–100] | 58/58 = 100% |
| Greenhouse | 42/45 = 93.3% [82.1–97.7] | 42/45 = 93.3% |
| Oracle | 19/26 = 73.1% [53.9–86.3] | 20/26 = 76.9% [57.9–89.0] |
| Other ATS | 15/19 = 78.9% | 15/19 = 78.9% |
| Careers sites | 28/89 = 31.5% [22.8–41.7] | 67/90 = 74.4% [64.6–82.3] |
| **Fast tier** | 254/291 = 87.3% [83.0–90.6] | 300/324 = 92.6% [89.2–95.0] |
| **Slow tier** | **0/48 = 0%** | **0/16 = 0%** |

- Routes after fixes: 295 immediate alerts, 4 review, 1 undecided, 4 rejected as postgraduate-only.
- Main remaining miss reason: the posting is on a site the monitor doesn't read (Leonardo, Crédit
  Agricole, RBC's graduate site, Apple…) or on a slow-tier firm.

**Fixes made after the first pass**:
- **Oracle**: wasn't paging (100 results per search). It now pages and uses the site's UK location facet
  to read the complete UK listing; J.P. Morgan went from 0 to 536 UK postings read.
- **Greenhouse**: programme type in custom metadata is used as a title hint.
- **New readers**: Jane Street (its own listing) and Amazon (job API).
- **14 job-board feeds** discovered from third-party apply links (Caterpillar, Rolls-Royce, BDO, bp,
  MUFG, NatWest…).

### 3d. Independent re-certification plan
The after-fix numbers can't be independent, so `tests/live_compare.py` re-measures during the 7-day run.
It takes postings simplytk first lists **after deployment** (they can't have influenced tuning), and
reports the monitor's recall and who detected each one first.

### 3e. Second-person labelling: **not done**
I can't provide an independent human labeller. `tests/second_labeller/` contains the export (labels
hidden), rules, and an adjudication script (agreement and Cohen's kappa, plus a disagreement list).
**This is outstanding.**

## 4. Priority 3: vacancy closure audit (`tests/test_outages.py`, `tests/test_state_persistence.py`)

| Evidence | Effect |
|---|---|
| HTTP 403 / 429 / 5xx, timeout, connection failure | **never** closure evidence: no miss counted, status UNVERIFIED if stale |
| Truncated or partially failed scan, source outage, source skipped | no miss counted |
| Posting still on the board but no longer matching rules | REJECTED (rule drift), not closed |
| Absent from 3 complete scans, own page live | UNVERIFIED ("off the listing but page live"), re-checked every 3 scans |
| Absent from 3 complete scans, link unreachable or inconclusive | UNVERIFIED, never closed on this alone (tested to 6 scans) |
| Absent from 3 complete scans and **verified removal** (404/410, explicit closure notice, redirect away with posting gone, Workday job API 404) | **CLOSED** |

Every transition is stored in the posting's `history`: time, from, to, reason and evidence (link check,
miss count). The tests simulate 429 with Retry-After, 500, timeouts, partial scans, dead and live links,
crashes, recovery after a crash, re-opening and duplicates. All pass.

## 5. Priority 4: reliability and security

- **Retry/backoff** (`tests/test_reliability_security.py`): 503→500→200 succeeds after 3 attempts with
  gaps ≥0.2s and ≥0.4s (exponential, with jitter). Retry-After is honoured (≥1s). 404 is not retried.
  Workable fails fast by design.
- **Crash recovery**: a crash pings the watchdog's /fail endpoint. The next run on a fresh runner starts
  from the last good state with identical statuses and no alerts.
- **Overlapping runs**: a second run on the same checkout exits immediately ("another monitor run is in
  progress"). On GitHub the workflow's concurrency group queues runs.
- **Redirects**: every hop and the final destination must be https and allowlisted (employer's own
  domains from firms.json or a known ATS). Tested: allowed chain passes; bad final destination, bad
  intermediate hop and https→http downgrade all fall back to the employer's page.
- **Security audit** (`tests/audit_security.py`, runs in CI): **PASS, no findings**.
  - monitor.yml: `permissions: {}` at top level, job `contents: write`; secrets NTFY_TOPIC, HEALTHCHECK_URL.
  - tests.yml and watchdog.yml: `contents: read`.
  - All Actions pinned to full commit SHAs. No secret echoed. No pull_request_target.
  - 42 tracked files plus full git history scanned for tokens, keys, the previously exposed topic,
    ntfy/healthchecks URLs and personal emails: none found.
- **Not done (needs the account owner)**: rotate the ntfy topic (create a new one, store only in the
  `NTFY_TOPIC` secret), create the healthchecks.io check and its `HEALTHCHECK_URL` secret, and confirm
  the watchdog fires by pausing the workflow once.

## 6. Priority 5: preserved functionality and inventory
- 933 firms = **451 fast tier + 464 slow tier + 18 with no source** (from INVENTORY.csv). 1,028 sources:
  1,020 enabled and 8 disabled, with reasons.
- Source status: OK 968, failing 26, blocked by bot protection 19, truncated 6, partial 1, disabled 8,
  no source 14.
- Unchanged and tested: fast and slow tiers, stable IDs, duplicate suppression,
  OPEN/UNVERIFIED/CLOSED, application links, INVENTORY.csv, STATUS.md.
- **Run time** (build container, 8 browser workers): normal runs 386s, 403s, 405s (P50 403s). On GitHub,
  add ~1.5 min of setup, so about 8 minutes per 10-minute slot: thin headroom. Overruns queue and don't
  overlap. Full and backlog runs took 685–847s.

## 7. Outstanding limitations
1. **Slow tier is blind to individual postings** (0/48 independent). 464 firms rely on careers-page
   watching, which catches new programme headings, not vacancies. They need job-board feeds, or they
   should be treated as unmonitored.
2. **Precision target not demonstrated**: 94.4% first pass and 96.7% after fixes, both with lower CI
   bounds under 98%.
3. **Single annotator**: no second-person labelling or adjudication yet (kit provided).
4. **Sites not read**: Apple, Leonardo, Crédit Agricole (jobs.ca-cib.com), RBC graduate site, and other
   custom portals. Plus 19 bot-protected sources (Citadel, SIG, NatWest, Bloomberg…), not bypassed.
5. **Review digest is ~47% relevant**: about half of what it holds isn't useful.
6. **Runtime headroom**: the schedule moved to every 15 minutes after Workday searches were throttled to avoid rate limits.
7. **Not yet deployed**: the 7-day operational certification, live alert delivery and the watchdog
   are unproven in production.

## 8. Reproduce
```bash
python -m pytest -q tests
python tests/eval_production.py
python tests/eval_challenge.py
python tests/eval_blind_e2e.py tests/labelled_blind2_e2e.jsonl
python tests/audit_security.py
```
