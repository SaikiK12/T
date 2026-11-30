# Critic report: R535 gap_breadth_ext_v1 PREREG (frozen 2026-11-30 21:00:41 UTC)

Summary: 9 ERRORs and 7 UNCLEARs. The most important ERROR is Q6-E1: the page lets a HOLDS keep the December money
stake, but the lab's own block rule (CLAUDE.md:148) says a pass that leaves the Harvey floor above 10% buys a second
forward period, not money. With the page's prior of 0.70, a t of 1.0 leaves a floor of 0.21. The second most important
is Q4-E1: the page's "seen" section omits R508 (Kraken + Hyperliquid, the pair of the December card A1), whose
2025-11-17..2026-11-15 result is PASS and whose October 2026 monthly figure is in the lab's own note. The power and
hash arithmetic is largely right, except P(FADED) (Q3-E1) and a window label that hides the forced-exit day (Q2-E1).
The reproduction check does not do what the page says (Q1-E1).

Path convention: P = /home/user/T/experiments/gap_breadth_ext_v1/PREREG.md, R = scripts/run_gap_breadth_ext.py,
F = scripts/fetch_gap_ext.py (all under /home/user/T), O = experiments/gap_breadth_v1/PREREG.md.

## Q1. Code against page

Verdict: OK on most points, ERROR on two.

- OK: decided window. P:44 "2026-10-01..2026-11-16"; R:40 `OOS = ("2026-10-01", "2026-11-16")`. 47 days is correct.
- OK: verdict. P:48-50 vs R:64-69. R's `ann_pct <= 0` is the same as mean <= 0. HOLDS needs t >= 1.0.
- OK: TOL 1e-12 (R:42) and REPRO_LAST 2026-09-29 (R:39), as P:42.
- OK: venues extended are binance, gate, bitfinex (F:39-40 FLOORLESS/FLOOR; F:45-50 HELD). Held row wins on duplicates
  (F:69 `drop_duplicates("t", keep="first")` with held first, F:136, F:152, F:169).
- OK: hashes. All 15 hashes in P:107-121 match `sha256sum` of the files, and the symbols.csv hash equals R525's.
- OK: timeline. spec.toml and symbols.csv written 20:59:29; check 20:57; PREREG.md 21:00:31 with PREREG.sha256 at
  21:00:41; Bitfinex fetch directory 21:02:12, all after the freeze (ls --time-style on the two folders).
- ERROR Q1-E1: the reproduction check does not test what P:42-43 says ("every pair's 1x daily net ... must equal
  R525's saved series ... On any gap ... REPRODUCTION_FAILED"). R:49-51 compares only `s.index.intersection(r.index)`,
  and `.abs().max()` skips NaN. Days that R525 has and the new series lacks are never counted, and a NaN on a shared
  day is ignored. R:96 flags only `max_gap is None` or > TOL. R:49 `ref[name]` raises KeyError, which crashes rather
  than writing REPRODUCTION_FAILED, if a pair is absent. So P:80 "the run stops cleanly if it happens" is not
  guaranteed. Fix before the run: require the day count per pair to equal R525's count up to 09-29, with no NaN.
- ERROR Q1-E2: P:32-33 "It refuses to write while Binance's or Gate's November archive is unpublished". F:127-138
  writes Binance klines_1h files in the first kind pass. The funding gate (F:132-133, text "nothing written") runs only in
  the second pass, so Binance klines are written before the refusal. No manifest is written (F:228 comes after), so the
  partial folder is not a valid input, but the claim is false.
- UNCLEAR Q1-U1: F:176 says check reads "cached files only". binance_new calls bdata.fetch (F:87), which downloads when
  a file is not cached (lab/data.py:125-134). It is network access, not cache-only. The "nothing after 09-30" claim (P:36)
  holds because of the time filter.
- UNCLEAR Q1-U2: P:80 "the September check passed, so this is unlikely". The check covers BTC/ETH/SOL for Binance,
  BTC/ETH for Gate and BTC/ETH for Bitfinex (P:35-36), 7 coins out of 113-178 per pair. The evidence is thin for "unlikely".

## Q2. R525 quoted numbers

- OK: "2025 +2.19%". O report.json:248 `"2025": 2.1908` (ann pct).
- OK, with a caveat: "about 7 live a day". Full-history mean is report.json:251 `pairs_live_mean: 7.14`.
- ERROR Q2-E1: P:61 "R525's seen daily nets, 2025-10-01..2026-09-29: annual +7.25%, Sharpe 4.19". Recomputed from
  O results/pair_daily_net_1x.csv (portfolio = row mean over live pairs; scratch chk2.py). For 2025-10-01..2026-09-29
  (364 days) the result is ann 7.47%, Sharpe 4.34 (sqrt 365). The page's 7.25% and 4.19 reproduce only with 2026-09-30
  included (365 days: 7.254%, Sharpe 4.188). 09-30 is R525's forced-exit day (P:38-39 names it). So the window label is
  wrong and the power input contains the forced-exit day.
- ERROR Q2-E2: P:60 supply "about 7 live a day in R525's history" is a full-history average. Over 2025-10..2026-09 it
  is 11.3, and in Sep 2026 it is 12.0 (CSV; all 12 pairs have started by 2025-12-01). The window's supply is about 12
  pairs. The supply line understates it.
- UNCLEAR Q2-U1: P:65 "mean > 0 in 93%, t >= 1 in 83%". Recomputed over 682 windows of 48 observed rows from 2024-10-01,
  the result is 91.8% and 82.3% (NW lag 10, formula of lab/stats.py). The gap may be a definition (windows through 09-30,
  or calendar days). The page must state it.
- OK: quotes. STRATEGY_BOOK.md:58 contains "l'usure : environ −30 % du niveau par an (cycle 8)" exactly.
  december_decision_20261125.md:7 contains "the non-Kraken pairs at about zero in 2026" exactly.

## Q3. Power and forecast arithmetic

- OK: 4.19 × sqrt(47/365) = 1.5035. P(t >= 1): full (t = 1.50) 0.693 (P:62 "0.69"); half (t = 0.75) 0.402 (P:63 "0.40");
  no edge 0.159 (P:64 "0.16").
- OK: P(HOLDS) = 0.70 × 0.55 + 0.30 × 0.16 = 0.433 (P:75 "0.43"). The 0.55 is the 50/50 mix of 0.693 and 0.402 (0.545);
  the weights are not stated.
- ERROR Q3-E1: P:76 "P(FADED) ≈ 0.70 × 0.10 + 0.30 × 0.50 ≈ 0.22". Under the page's own normal model, P(mean <= 0) is
  Phi(-1.50) = 0.066 at full strength and Phi(-0.75) = 0.226 at half strength. The 50/50 mix (the same mix behind 0.55) is
  0.146. So P(FADED) = 0.70 × 0.146 + 0.30 × 0.50 = 0.25, not 0.22. The 0.10 has no source on the page. The implied WEAK
  falls from 0.35 to about 0.32.
- UNCLEAR Q3-U1: the 30% bucket ("edge below half") is modelled at zero edge (0.16 and 0.50, P:75-76). That is a bound, not
  the bucket. At a quarter-strength midpoint (t about 0.38), P(HOLDS) is about 0.47 and P(FADED) about 0.21. State the model.
- UNCLEAR Q3-U2: the prior 0.70 (P:72-73) is not derived. A decay of -30% a year (STRATEGY_BOOK.md:58) puts the Oct-Nov level
  near 0.8 of the last-year mean, above half. The "non-Kraken about zero in 2026" input is window-inclusive (Q4-U1).
- UNCLEAR Q3-U3: the power uses an iid-type t (4.19 sqrt(n/365)); the verdict uses NW lag 10. On the seen year NW t is 5.26
  and iid t is 4.33 (scratch chk.py). So the power curve is not for the verdict's statistic (see Q5-1).

## Q4. "What the author has seen" (P:89-98)

- ERROR Q4-E1: R508 (Kraken + Hyperliquid) is not named. Its report (experiments/xfund_eea_v1/results/report.json) has
  window ["2025-11-17","2026-11-15"] (lines 4-5), 1x ann 24.28% (line 14), verdict PASS (line 108). So the same Kraken and
  Hyperliquid legs were run through October and November 2026. docs/reviews/breakthrough_20261121.md:26 says "R508's
  monthly return fell from 4.5% (January) to 0.9% (October)", so October 2026 of this exact book was read in monthly form.
  This pair is R525's kraken+hyperliquid and the December card A1 stake ("mise 1 : 2 000 €", STRATEGY_BOOK.md:55-57).
  The seen section must name it.
- ERROR Q4-E2: P:91 "Their verdicts are known to me; their October-November means by coin are not." The reports hold the
  window in year blocks. R511 (experiments/xfund_kaster_v1/results/report.json:76) has "2026": 319 days, window to 11-15.
  R515 (experiments/xfund_kokx_v1/results/report.json:90) has "2026": 77 days. A 2026 block includes October and November.
  The page says "not split by month" only for R519, and does not say the aggregates are known.
- ERROR Q4-E3: P:92-93 "Deribit + Hyperliquid was run by R519 ... one of the twelve books, with this window inside its
  full-window result". R519's own decided verdict is FAIL (experiments/deribitgap_v1/results/report.json:100); its checks
  are all false (lines 101-106); the primary static book has 1x ann -2.39% and NW t -1.81 (lines 16-18). The book that
  passes is R519's secondary, R275's book (the one R525 uses): 1x ann 4.52%, t 7.0 (lines 112-113 region), with calendar
  2026 at +4.46% over 320 days (line 207 block), which includes the window. The page names neither the FAIL nor which book
  passed. breakthrough_20261121.md:20-21 calls it "R519's reported book" without the FAIL.
- UNCLEAR Q4-U1: the prior input "the non-Kraken pairs at about zero in 2026" (december_decision_20261125.md:7; P:73) is
  likely built on 2026 data that includes the window (R519 primary 2026 +0.78%, report.json:82). The page should say the
  prior is not window-independent.
- UNCLEAR Q4-U2: KuCoin's held files were rebuilt 2026-11-18 to 2026-11-18 01:00 UTC (data/kucoin_hist/manifest.json,
  until_ms 1794963600000). Window data was in hand. P:94-95 says only that no PREREG names a KuCoin read, which is narrower
  than "not seen".
- OK: Binance, Gate and Bitfinex after 09-30 were not computed (P:96-98). The check fetch ends at 10-01 exclusive (F:196).

## Q5. Pre-mortem (not named on the page)

1. Serial structure in the verdict statistic. The seen-year portfolio has lag-1 autocorrelation -0.28; lag 5 is +0.15 and
   lags 2-10 are small (scratch chk2.py). NW t (5.26) is larger than iid t (4.33) because of it. A day-boundary artefact
   (funding stamps, Deribit's 00:00 UTC closes per R519, daily candles for Kraken, KuCoin and Hyperliquid) can produce
   negative lag-1 and inflate t. Also NW lag 10 is shorter than the 3-4 week hold (O:51, "over about 3-4 weeks of hold").
   Placebo first: shift the day cut by 8 h and 12 h and see whether lag-1 and t move.
2. Kraken funding formula. STRATEGY_BOOK.md:58 lists "formule de financement Kraken non vérifiée" as the weak link.
   The reproduction test shows only that the code path matches R525. A formula error is in both runs and no check can see
   it. Kraken is the money sleeve (P:57).
3. Cost and universe. The decided statistic is at 1x (7 bp) (P:66-67), while the page itself cites measured Kraken costs of
   15-20 bp. A HOLDS can pass with a 2x mean at or below zero. The universe is frozen at 2026-09-30 (P:25), so listings after
   that date, where funding gaps are largest, are not in the window. The answer covers old coins only, and the page
   does not say so.

## Q6. Anything else favourable to a clean story

- ERROR Q6-E1 (money mapping): P:54-55 "HOLDS or WEAK: ... no rule changes" and "The December rule and dates do not change
  on this result." CLAUDE.md:148 says "As a block only: a pass leaving that floor above 10% buys a second forward period,
  not money". With the page's own prior (pi = 0.70) and t = 1.0: BF = exp(-1/2) = 0.607; PO = 0.30/0.70 = 0.429;
  BF x PO = 0.260; floor = 0.260 / 1.260 = 0.21, which is above 10%. So under the lab's rule a HOLDS at the page's
  threshold buys a second forward period, not the December stake. The page must say so.
- UNCLEAR Q6-U1: the HOLDS bar is NW t >= 1.0 (P:48), while the R525 PASS bar is NW t >= 3.0 (O:42). The lower bar is not
  justified, and with 47 days t = 1 is weak evidence.
- UNCLEAR Q6-U2: the decided statistic is at 1x only, so the verdict that sets the stake ignores the 2x and 3x rows the page
  calls realistic (P:66-67).
- Pre-mortem 1 (P:79-80) is weaker than stated because of Q1-E1.

## Counts
ERROR: Q1-E1, Q1-E2, Q2-E1, Q2-E2, Q3-E1, Q4-E1, Q4-E2, Q4-E3, Q6-E1 (9).
UNCLEAR: Q1-U1, Q1-U2, Q2-U1, Q3-U1, Q3-U2, Q3-U3, Q4-U1, Q4-U2, Q6-U1, Q6-U2 (10).

Scratch (not in repo): /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/chk.py, chk2.py,
held2.py, hl.py.

Not checked: base_rates.py (60% of 30), the R519 pair-level equality with R525's deribit+hyperliquid (assumed from
the R275 secondary), the R515 verdict beyond its report, and the Bitfinex progress files (1,568 lines, not parsed).

---

## Verified by me (the session), 2026-11-30, before any fetch inside the window
- **Q4-E1 confirmed.** `experiments/xfund_eea_v1/results/report.json`: window ['2025-11-17', '2026-11-15'], verdict
  PASS, primary n 343, ann_1x_pct 24.28. `docs/reviews/breakthrough_20261121.md:26` reads "R508's monthly return fell
  from 4.5% (January) to 0.9% (October)". The PREREG's seen section left R508 out.
- **Q4-E2 confirmed.** Both `xfund_kaster_v1` and `xfund_kokx_v1` reports hold a "2026" block; windows end 2026-11-15.
- **Q4-E3 confirmed.** `experiments/deribitgap_v1/results/report.json`: verdict FAIL; primary n 1256, 1x −2.39%,
  t −1.81; secondary_r275 1x +4.52%, t 7.02.
- **Q2-E1 confirmed.** R525's daily portfolio 2025-10-01..2026-09-30: +7.25%, Sharpe 4.19 (365 days); to 09-29:
  +7.47%, 4.34 (364 days).
- **Q2-E2 confirmed.** Mean live pairs in September 2026: 12.0.
- **Q3-E1 confirmed.** Φ(−1.50) = 0.067, Φ(−0.75) = 0.227, so P(FADED) ≈ 0.25 by the page's model.
- **Q1-E1 confirmed** from the code (`reproduction_gaps` uses the index intersection; `max` skips NaN).
- **Q1-E2 confirmed** from the code order in `fetch_binance`.
- **Serial dependence confirmed:** lag-1 autocorrelation −0.286; NW t 5.26, iid t 4.34 (seen year to 09-29).
- **Q6-E1 not adopted.** The block rule stops a pass from buying money; R535 maps no result to money (HOLDS and WEAK
  change nothing; FADED can only lower a stake).
- **Actions:** `experiments/gap_breadth_ext_v1/DEVIATIONS.md` (corrections, a ten-pair reported row, a stricter
  reproduction check in `scripts/check_gap_ext_post.py`); `scripts/seen_rounds.py` (L071).
