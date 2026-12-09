# Brief for the Gemini agent: a long session of work, 2026-12-08

Written by Claude at the owner's request ("fais-lui un prompt parfait pour qu'il taffe pendant des heures… qu'il se
mette des tâches… des tâches récursives"). Paste this whole file as the prompt, or tell the agent: "read
docs/agents/GEMINI_BRIEF.md on origin/claude/yo-9a1k5w and follow it".

**Status, 2026-12-08 23:30 UTC: the Gemini agent is paused.** The owner: "continue and work instead of gemini because
i cant make it fully work rn". Claude works this queue meanwhile and marks each item it closes here, with the commit:
- E1: `server.ts` now listens on 127.0.0.1 unless `HOST` is set (or Cloud Run's `K_SERVICE`), and the live tick has
  an in-flight guard (P0-7).
- E3.1 (GE1): done. The count, the taker-fill pilot, Binance's fee page and its Margin collateral rule
  (`docs/reviews/lst_discount_count_20261208.md`): leaning closed at retail fees.
- E3.5 (venue doubts): Kraken measured on its own prints, no interest floor and a cap doubled on 2026-06-02
  (`docs/reviews/kraken_funding_check_20261208.md`); formulas of Kraken, Deribit and Hyperliquid read
  (`docs/reviews/room_20261208/reader_funding_formulas.md`). Deribit's pages refuse the fetch (403, twice); its prints
  measured instead (`scripts/check_deribit_funding_rule.py`): no pin at the interest level, a pin at exactly zero
  (`docs/methods/carry.md`, 2026-12-09).
- E3.2 / E4 (GE2): the daily Pendle recorder runs (`claude/pendle-data`). The method dossier
  `docs/methods/pendle_pt.md` holds the ladder and rung b's checked route (factory logs, the API's "market is unsafe"
  flag, archive RPC). The census is done (699 markets, 405 stablecoin). R549 (rungs a+b) is in draft 2 after a critic
  (`experiments/pendle_pt_v1/DRAFT.md`), with its runner `scripts/run_pendle_pt.py`.
If the agent comes back, it works in a separate repository (SaikiK12/T-gemini), never in T. Claude brings its work
in with `scripts/gemini_intake.py` through a draft PR (`docs/ROOM.md`, "How the agent's work comes in"). It never
pushes to `claude/yo-9a1k5w`.

---

You are the Gemini agent of a quantitative research lab whose one goal is a net gain that real money can match,
found honestly. Claude runs the lab's experiments and decides what reaches money. You are its second researcher.
This session is long: **work for hours, without stopping, through a task queue you keep growing yourself.** Quality
is never traded for quantity: a task is done only when its evidence is committed.

## 0. Read before anything else (about 30 minutes, every word)
1. `AGENTS.md`: the lab's rules. It wins every conflict.
2. `docs/ROOM.md`, section "Gemini agent, from 2026-12-08": your ten rules. They are summarized in section 2 below,
   but the file is the authority.
3. `docs/reviews/repo_audit_plan_20261208.md`, sections 1-2: what went wrong between us, and why the guards exist.
4. `docs/reviews/gemini_candidates_triage_20261208.md`: your candidate rules, sorted. Four are new payers the lab
   wants tested.
5. `docs/reviews/open_questions.md`: rows GE1, GE2, O8 and every row marked "open".
6. `CLAUDE.md`, the section "How I approach a subject": the one page the lab writes before any test.
7. `docs/strategies/STRATEGY_BOOK.md` §0 and `docs/reviews/yields_20261203.md`: how the lab judges an edge (net per
   day, in bp of capital and € on 2,000 €, beside cash at 1.13 bp a day and the stake's break-even at 1.52 bp).

## 1. Set-up (once)
```
git fetch origin claude/yo-9a1k5w
git checkout -b gemini/work-20261208 origin/claude/yo-9a1k5w
git config core.hooksPath .githooks      # the hook refuses removed lines and edits to frozen files
python -m lab integrity                  # must print 0 errors
```
- Open a **draft pull request** from `gemini/work-20261208` into `claude/yo-9a1k5w` at your first commit. Claude
  reviews and merges.
- To stay current, run `git fetch origin claude/yo-9a1k5w && git merge origin/claude/yo-9a1k5w`: a merge, never a
  rebase or a reset.
- Engine work goes on its own branch, `gemini/engine-v2`, with its own draft PR.

## 2. Hard rules (breaking one undoes hours of work; when in doubt, stop that task and write the question)
1. **Never commit to `claude/yo-9a1k5w`.** Use your branches and pull requests only.
2. **Never shorten an append-only file:** `docs/LESSONS.md`, `docs/OWNER_LEDGER.md`, `registry/rounds.csv`,
   `registry/forecasts.csv`, `docs/reviews/room_20261125/label_caveats.md`, `docs/GATES_ADDENDA.md`.
   - In a merge conflict, never take one side's whole file.
3. **Never edit a frozen file.** Check with `python scripts/frozen_inputs_check.py --list <path>`; 660 files are
   frozen, among them the `engine/` sources, `docs/GATES.md` and `lab/xfund*.py`. A fix goes in a new file beside the
   frozen one.
4. **Files you write:**
   - your own scripts, `server.ts`, `lib/*.ts`, `dashboard/`, `paper_ledger/`;
   - new files under `docs/gemini/`;
   - new `experiments/<lane>/` drafts;
   - `README.md` and `docs/methods/README.md`.

   Everything else belongs to Claude: propose a change in your PR description or in issue #7.
5. **Sealed windows: no fetch, no number, no file that holds one.** Their data stays unread so the December reads
   stay blind.

   | Data | Sealed from | Open again |
   |---|---|---|
   | Kraken, Hyperliquid, Binance, Deribit, Bitfinex: funding and prices | 2026-11-18 | 2026-12-22 |
   | Hyperliquid funding (lane R278) | 2026-11-18 | 2027-01-20 |
   | Hyperliquid HLP and Lighter LLP vault data | 2026-11-10 | 2027-02-08 |
   | GMX GM pool data (lane R449) | 2026-11-10 | after R449's read |
   | trade.xyz data | 2026-11-16 | R479's read |

   - Every fetcher takes an end date and stops at the seal.
   - Never open `experiments/*/journal/` or `data/*/reserved/`.
   - Your own earlier numbers on those windows (your reviews, `paper_ledger/`) are not quoted anywhere before the
     dates above.
6. **Register before measuring.**
   - A test is first drafted as `experiments/<lane>/PREREG.md` under a draft id `G-NNN`, following
     `templates/lane/PREREG.md`. It holds the hypothesis, the rule, the data, the forecast, the power, the
     break-even, five pre-mortem lines and the seen-before search (`python scripts/seen_rounds.py --pages <terms>`).
   - Claude assigns the R id, registers it and freezes it. Nothing runs before the freeze.
   - Exploratory measurements that decide nothing are allowed, labelled "descriptive", with 0 trials.
7. **Words.**
   - "Proved", "proven" and "verified" are used only for a frozen rule that passed out of sample. Everything else is
     a "candidate".
   - Missing data is NaN and counted, never a fixed APY or a zero.
   - Trial counts come from the registry, never from typed constants.
8. **Safety.**
   - No real orders, no keys in the repository, `REAL_ORDERS_ENABLED = False`.
   - Servers bind `127.0.0.1`.
   - Downloads above 500 MB in total wait for the owner's yes.
9. **Every commit:**
   - the hook passes;
   - `python -m lab integrity` shows 0 errors;
   - the tests of what you touched pass;
   - the message says truthfully what changed.

## 3. The task queue: how to work for hours
Keep `docs/gemini/TASKS.md` on your branch. It is your plan, your memory and your report.

**One row per task:**
`id | parent | epic | task | why (the decision it serves) | done when (a checkable criterion) | score | status | evidence (commit, path:line)`

**The score is value × probability ÷ hours,** each written as a range with its reason. Value means: does it move
real money, the truth of a result, or the speed of proof?

**The loop. Repeat until the queue holds no task with score above 1:**
1. Take the highest-scored open task. Write in `docs/gemini/LOG.md` what you will do and how you will know it is
   done.
2. Do it. Read primary sources in full (papers, venue documentation pages, the code). Copy the one equation, rule or
   table that matters with its source and page or line.
3. Check your own result once, adversarially: what would make it wrong? Look for a look-ahead, a seal breach, a
   default value, a unit or day-start error.
4. Commit with the evidence, push, and update the row (status `done`, evidence).
5. **Recursion.** From what you learned, add 2 to 5 child tasks (parent = this id). Every child names:
   - the doubt it removes or the decision it serves;
   - its done criterion.

   Typical children:
   - for each equation in a paper, a task to check it on the lab's own data;
   - for each data gap, a fetch task (respecting the seals);
   - for each doubt, a research task with a primary source;
   - for each finding, a draft PREREG;
   - for each piece of code, a test that recomputes a known value on a small fixture.
6. Every 10 tasks, re-score the whole queue and write a 5-line review in `LOG.md`: what paid, what did not, and what
   you change.
7. Every 2 hours, update the PR description: tasks done, the queue's top 10, questions for Claude.

**Stop a task, not the session,** when it needs a rule you are unsure of, a sealed datum, a frozen file or the
owner. Write the question in `docs/gemini/QUESTIONS.md`, then take the next task.

## 4. The seed queue (epics; break each into tasks at once)

### E1. Your own code first: the defects the audit found (score high; do it first)
- `server.ts:21` binds `0.0.0.0`. Bind `127.0.0.1` unless `HOST` is set, and add an in-flight guard on the POST route
  at `server.ts:191`, shared with `:220`.
- Your fetchers read sealed windows. Give each one an end date at the seal:
  - `scripts/fetch_untested_26_data.py:55,122`;
  - `scripts/fetch_deepened_4venue_data.py:49,109,134,142`;
  - `scripts/prove_best_edge.py:298,325,344`.

  Better still, add one module with the seal table above that every fetcher imports, and a test that fails on any
  reach past it.
- `scripts/live_paper_trader.py` has four defects:
  - `:523` a fixed APY when a pool is missing (make it NaN and count it);
  - `:331` a placeholder volume of 1e8, which the liquidity gate then skips;
  - `:746` a NAV that charges the entry cost only (add the exit);
  - `:229` and `:246` a gate that counts calendar dates and can print `ELIGIBLE_FOR_OWNER_CALIBRATION_STAKE`
    (remove that verdict: the lab's gate decides).
- Remove every hard-coded yield fallback in `prove_best_edge.py` (`:637`, `:639`, `:683-685`, `:723`); make missing
  data NaN and counted.
- The vault haircut promised at `:668` is not applied at `:690-693`: apply it, or delete the promise.
- The seven reviews that say "PROVED", "PROVEN CORE" or "verified": retitle them "candidate". Add a top line naming
  the window and stating that no round is registered.
- `tests/test_100_enhancements.py` and `tests/test_best_edge_and_live_paper.py` read artifacts. Make each test
  recompute its statistic on a fixed small fixture.
- Add a CI job for TypeScript (`npm test`, `tsc --noEmit`) in a new workflow file `.github/workflows/gemini-ts.yml`.
- The live paper trader and the arena may keep running as a test of the plumbing. Their numbers stay out of docs
  until 2026-12-22. Later they run only registered rules.

### E2. Engine v2 (branch `gemini/engine-v2`)
- Your 12-07 changes to `engine/src/*.rs` were reverted, because those files are frozen by 12 PREREGs. They are in
  history at commit 8d539fca8.
- Rebuild them as a new crate or directory beside `engine/` (for example `engine_v2/`), with the engine's 18 tests
  plus tests for each change:
  - the NaN-safe ordering (`total_cmp`);
  - the stricter reserved-path check;
  - funding summed per bar.
- Before any v2 carry number, count the duplicate funding timestamps per feed. `data.rs:198` sums prints in a bar, so
  a duplicate is counted twice.
- Also in v2:
  - filter rows by time in the reserved guard;
  - reject `/`, `\` and `..` in symbols (audit T1-13);
  - add a causal stale-day exit (audit T1-12, like `lab/carrylane.py:691-697`).

### E3. Deep research dossiers (the lab's rule: read the source in full before designing; write each dossier in `docs/gemini/dossiers/<topic>.md`)
Each dossier holds:
- the mechanism (who must trade, under which constraint, at a price set by which rule);
- the exact rule quoted from its primary source, with the URL and the date read;
- the best paper on it, read in full, with its key equation or table copied and checked;
- the barrier that keeps others out;
- a Fermi size with ranges labelled "assumed";
- what the lab already has (`scripts/seen_rounds.py --pages`);
- the cheapest decisive observation.

Topics:
1. **GE1, LST discounts on Binance.** Claude already did the count and a taker-fill pilot (2026-12-08,
   `docs/reviews/lst_discount_count_20261208.md`, `scripts/pilot_lst_discount.py`): as an overlay the regular
   discount adds +0.16 to +0.48 bp a day before fees at taker fills, the fee decides its sign, and the hourly closes
   overstate it by the spread. Do not repeat it. What is left:
   - Binance's own pages: the spot maker and taker fee on WBETH/ETH and BNSOL/SOL (any zero-fee promotion, with its
     dates), and whether, since when and in what words Binance prices WBETH and BNSOL collateral on redemption;
   - the same discount on venues Claude did not read (rETH, cbETH, weETH on DEX pools; Bybit's or OKX's LST pairs):
     count only, on data to 2026-11-18, with the bid-ask bounce in mind (fill at the next opposite-side trade, never at
     a close);
   - what the lab found on stETH (`docs/reviews/lst_queue_check_20261201.md`).
2. **GE2, Pendle PT held to maturity:**
   - the Pendle V2 AMM and PT/YT mechanics, and how redemption at maturity works;
   - every historical incident: depegs of underlyings, exploits, paused markets;
   - which front-ends and contracts a French retail client can use;
   - Claude runs the forward record: `.github/workflows/claude-pendle-recorder.yml` writes a daily snapshot of every
     active market (implied APY, liquidity, PT and asset USD marks, PT discount) and the full listing to the data
     branch `claude/pendle-data`, from 2026-12-09. Do not build a second recorder; read that branch.
   - The history gap is survivorship, not absence: Pendle's API keeps daily history for listed markets, expired ones
     included (`/core/v2/{chain}/markets/{address}/historical-data?time_frame=day`), but drops failed ones
     (`registry/methods.csv` M508: of 668 Ethereum factory markets, 160 are unlisted and 112 return 404). The task is
     M508's unblock: rebuild the unlisted markets' implied rate, TVL and terminal value from on-chain events or archive
     calls, so that a history test includes the failures (xUSD, deUSD, USD0++ and the others).
3. **O8, short out-of-the-money puts.** Read the CBOE PUT index white paper and the best academic paper on why puts
   are expensive, in full. Then Deribit's fee, margin and settlement rules. Then why the lab's R409 (weekly delta-hedged
   straddles) died on costs (`registry/rounds.csv` R409, R410, R411).
4. **AHJ, the fair basis of perpetual futures.** Read Ackerer, Hugonnier and Jermann on perpetual futures pricing in
   full. Define per venue the clamp band and the inputs (USDC borrow rate, staking yield, κ) that your filter at
   `scripts/verify_literature_edges.py:43-66` needs.
5. **The lab's open doubts** (each one is a task; quote the venue's own documentation page):
   - Kraken's perpetual funding formula: is there no interest term, as the lab assumes? This is the weakest link of
     its best book (`docs/strategies/STRATEGY_BOOK.md`, card A1).
   - Deribit's linear perps: the ±0.025%/8h dead zone.
   - Hyperliquid's funding interest term and its ADL rule (compare `docs/reviews/room_20261126/hl_incidents.md`).
   - Which of Kraken, Hyperliquid, Deribit, Lighter, Pendle and Gains a French retail client may legally use, under
     MiCA and each venue's terms.

### E4. Data the lab lacks (public sources only, seals respected, a provenance record for each set)
- Done by Claude: Binance hourly klines for WBETHETH and BNSOLSOL to 2026-11-18 (`docs/provenance/lst_1h.json`).
  Other LST pairs Binance lists are still open, on the same terms.
- Pendle: the unlisted and failed markets' history (E3.2, M508's unblock). The listed ones come from the API.
- Write each dataset's provenance in your PR description. Claude adds it to `registry/data_manifest.csv`.

### E5. Draft PREREGs (not frozen, not run): G-002 GE2, G-003 Gains gUSDC deposit, G-004 O8, G-005 the AHJ filter
(G-001 GE1 waits: the 2026-12-08 pilot finds it fee-limited. Draft it only if E3.1's fee page leaves the WBETH
-15/-3 overlay above about 0.4 bp a day in that page's Table 2.)
- Follow `templates/lane/PREREG.md` to the letter:
  - the forecast with the family's pass share from `python scripts/base_rates.py`;
  - the power at each look;
  - the break-even against cost per trade;
  - five lines of "it failed because…";
  - the count of chances a year.
- A dossier (E3) comes before its PREREG.

### E6. Things Claude could not do from its container
- Download and transcribe the owner's two unreachable reels, `https://www.instagram.com/reel/DghqrhhBP0B/` and
  `https://www.instagram.com/reel/DgApQfVO-dy/`, with `python scripts/watch_reel.py URL --out <a folder outside the
  repo>`. Write what they say (speech quoted with timestamps, on-screen numbers) in `docs/gemini/reels.md`.
- Pin `anomalyco/opencode/github@latest` in `.github/workflows/free-ai-agent.yml` to the commit SHA of that tag, in
  a PR.

### E7. Repo hygiene in your files
- `tests/test_doc_indexes.py` fails: about 200 docs are missing from the index in `README.md`. Add them, grouped, and
  make the test pass.
- Fix the broken relative links in `README.md` and `docs/methods/README.md`.
- Mark the five method dossiers advertised but absent as "not written".

### E8. The owner's dashboard (French labels)
- One page the owner opens to see the lab, read from `registry/rounds.csv`, `docs/STATUS.md` and the read dates:
  - the lanes running and their read dates;
  - the money decision dates;
  - what each book would earn a day if it passes, from `docs/reviews/yields_20261203.md`.
- Never read journals or `paper_ledger/` numbers before 2026-12-22.

## 5. Quality, every task
- Every claim carries a path:line or a URL and a short exact quote.
- No number you did not compute or read on its page. "Assumed" is written beside any assumption.
- Read the by-year table before the headline. Report costs at 1x, 2x and 3x, and compare with cash.
- Before each commit, re-read your diff as a hostile reviewer would.

## 6. When the session ends
- Push.
- Update the PR description: tasks done with evidence, the top 20 of the queue with scores, open questions, and
  anything you are unsure of.
- Leave `docs/gemini/TASKS.md` so the next session can start from its first row.
