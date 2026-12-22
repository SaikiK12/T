# d_macro_release_fwd_v2 (R754): known runner gaps, disclosed before the first event

Written 2026-12-22 by unit XASSET2 (wave 2), before R754's first event: NFP at 2027-01-08 13:30 UTC, which comes due
at 2027-01-10 00:00 UTC. R754's PREREG, runner (`scripts/forward_d_macro_release_v2.py`) and tests are frozen and
unchanged. None of the gaps below reads a price or an outcome, and none changes the rule, the window or the read date.
Each can only lose an event, a release or a placebo coin. Gaps 1-3 come from review v2 of campaign edge-xasset-1
(2026-12-21) and were re-checked against the code on 2026-12-22. Gap 4 is operational.

## 1. A wrongly dropped release stays dropped
- **Code.** `_changes` (`scripts/forward_d_macro_release_v2.py:317-342`) appends a new schedule capture only if it
  moves a release or removes one. `load_calendar` (`:190-233`, through `absent_later`, `:180-187`) drops a release when
  the first later capture of its type and year, taken before the release, does not list it.
- **Gap.** A capture that parses only part of a page (one row failing the BLS regex, for example a footnote marker
  between date and time) drops that release. The next correct capture lists it again at its old time, so `_changes`
  returns nothing, the capture is not appended ("captures agree ... nothing appended") and the release stays dropped.
- **Reproduced 2026-12-22** on a scratch lane with the committed 2027 FOMC rows: a capture of 2027-02-01 without the
  June meeting gives `_changes` = `[('FOMC', '2027-06', 'removed')]` and is appended; the full capture of 2027-02-02
  gives `[]` and is not; `load_calendar` returns 31 events with June dropped. With the full capture appended by hand
  it returns 32 events and drops nothing.
- **At the read.** Check every entry of `releases_dropped` (in `results/status.json` and the read) against the
  official calendar. A release that did happen at its listed time was dropped by a parse error. Restoring it means
  appending one correct capture to `journal/calendar_checks.csv`, a bot-written journal, so it needs the owner's
  decision and an entry in this file. A successor lane should append any capture that lists a dropped release again.

## 2. Placebo files get no publication grace
- **Code.** `fetch_day` counts the 7-day grace (`PUBLISH_GRACE_D`, `:83`) from the end of the file's own UTC day
  (`:372`). An event comes due when its last clock day ends (`run()`, `:516`).
- **Gap.** The placebo clocks are 1 and 2 weeks before the event, so their files are past grace when the event comes
  due. A non-404 failure on such a file (a 5xx or a timeout), after the four tries of `get()` (`:242`, about 7 s), returns status
  `error` at once, and the ticket is final. The event's own day raises `FileError` and waits.
- **Reproduced 2026-12-22** with a failing opener (HTTP 503) at the first event's due time 2027-01-10 00:00 UTC: the
  1-week placebo day 2027-01-02 returns `error`; the event day 2027-01-08 raises `FileError` (its grace ends
  2027-01-16 00:00 UTC).
- **Impact.** Placebo coins feed `placebo_t`, one of the PASS conditions of R750's rule. One transient outage during
  the 09:23 run can remove placebo coins for good. At the read, count the `error` rows of `journal/files.csv` and of
  the placebo rows in `journal/tickets.csv`, and report them with `placebo_t`.

## 3. Other per-event exceptions never time out
- **Code.** `run()` (`:529-533`) catches any exception other than `NotYet`/`FileError`, counts the event as waiting
  with an error and moves on. There is no grace path. `main()` exits 1 on any `ERROR` line (`:712-714`).
- **Gap.** Such an event waits every day until the read, which lists it under `events_without_ticket` (`:626`). The
  job stays red the whole time, and a job that is always red hides new failures.
- **For whoever watches the workflow:** read the `ERROR` lines of each run, not the red or green state.

## 4. The workflow is not on the default branch yet
- `.github/workflows/claude-d-macro-release-fwd.yml` (cron 09:23 UTC) is on `kiro/edge-xasset-1` and
  `kiro/campaign-1` only. On 2026-12-22 `git ls-tree origin/claude/yo-9a1k5w .github/workflows/` lists no such file.
  GitHub runs scheduled workflows only from the default branch, so nothing is ticketed until PR #107 reaches it.
- Late tickets are still correct, because the runner reads historical data.binance.vision daily files. But a file
  whose day ended more than 7 days before the first run gets a single attempt: a non-404 failure is `error`, a 404 is
  `missing`, and both are final. **If the integration lands after 2027-01-16 00:00 UTC, the first event loses its
  grace window.**
- The workflow has never run on GitHub. Its only runs so far were local (summary sec. 3).

## What a successor lane should change (if one is opened)
- Count the grace from the first attempt, or from the event's due time, so placebo files get it too.
- Append any capture that lists a previously dropped release, so a later correct capture undoes the drop.
- Give other exceptions the same grace path as `FileError`, then ticket the event's coins as `error` with the reason.
