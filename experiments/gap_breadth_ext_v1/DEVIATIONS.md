# DEVIATIONS: gap_breadth_ext_v1 (R535)

## 2026-11-30, before any fetch inside the window and before the run: the room's critic found what the PREREG missed
- **Source.** `docs/reviews/room_20261130/critic_r535.md` (Haiku critic). Each item below I checked on the page
  myself; the checks are listed in that file's last section. The PREREG and its inputs stay as frozen.

### 1. "What the author has seen in this window" was incomplete, in the favourable direction
- **R508** (`experiments/xfund_eea_v1`) ran Kraken + Hyperliquid, one of the twelve pairs and card A1's money pair, on
  2025-11-17..2026-11-15 (`results/report.json`: window, verdict PASS, primary 1x +24.28%/yr over 343 days). I knew
  its October 2026 month: "R508's monthly return fell from 4.5% (January) to 0.9% (October)"
  (`docs/reviews/breakthrough_20261121.md:26`). The PREREG named R511 and R515 for Kraken and left R508 out.
- **R519** (`experiments/deribitgap_v1`): its decided static book FAILED (1x −2.39%/yr, t −1.81); its secondary
  book, R275's rule on Deribit + Hyperliquid (1x +4.52%, t 7.02), ran through 2026-11-17, so it covers this window
  too. The PREREG named R519 without its FAIL and without saying which book.
- **R511 and R515** reports hold 2026 blocks (`experiments/xfund_kaster_v1/results/report.json`,
  `experiments/xfund_kokx_v1/results/report.json`) that include October-November for Kraken's leg, not only the
  verdicts the PREREG mentions.
- **The search that should have written the section** (`python scripts/seen_rounds.py --venues
  kraken,hyperliquid,deribit,kucoin,bitfinex,binance,gate --start 2026-10-01 --end 2026-11-17`, built after the
  critic, L071) lists among rounds registered from R500 on: R508, R511, R513 (Kraken book costs to 2026-11-17), R515,
  R517 and R518 (HIP-3 dex lanes, not these venues' main perps) and R519. Older rows it lists are forward lanes on
  floor x floor pairs (R278, R279, R390) and rounds whose ranges end in October.
- **What it means.** On this window, Kraken + Hyperliquid and Deribit + Hyperliquid are seen books. The new
  information is in the other ten pairs and in the portfolio built from them. The decided verdict is read as "partly
  seen", and is never quoted as a fresh confirmation of card A1.

### 2. A reported row added before the run (not decided)
- **The ten-pair portfolio:** the decided statistic recomputed without `kraken+hyperliquid` and `deribit+hyperliquid`
  (same window 2026-10-01..11-16, same equal weight over the pairs live that day, mean, NW t lag 10), from
  `results/pair_daily_net_1x.csv`, by `scripts/check_gap_ext_post.py` after the run.
- **Reading rule, written now:** the FINDINGS shows the decided verdict and the ten-pair row side by side. If they
  differ in sign, or the ten-pair row would be FADED while the decided one is HOLDS, the result is written as
  "carried by the seen pairs".

### 3. A stricter reproduction check (Q1-E1)
- `reproduction_gaps` compares only the days both series hold, and `max` skips NaN, so a missing day or a NaN on a
  shared day would pass silently.
- **Added before the run:** `scripts/check_gap_ext_post.py` compares, for each of the twelve pairs, the full set of
  days and the NaN count of the run's series against R525's saved series up to 2026-09-29. Any difference makes the
  FINDINGS record REPRODUCTION_FAILED, whatever the runner printed.

### 4. The fetch's refusal is partial (Q1-E2)
- `scripts/fetch_gap_ext.py` writes Binance's klines before it checks for the November funding archive, so "it refuses
  to write while … unpublished" holds for funding and Gate, not for Binance's klines. The fetch is run only once both
  November archives are listed.

### 5. Numbers in the PREREG, corrected here (the PREREG keeps its text)
- **Power inputs.** "2025-10-01..2026-09-29: annual +7.25%, Sharpe 4.19" included 2026-09-30, R525's forced-exit
  day. Through 2026-09-29: +7.47%, Sharpe 4.34, so the expected t over 47 days at full strength is about 1.56, not
  1.50.
- **Supply.** "About 7 live a day" is R525's full-history mean (7.14). In September 2026 all twelve pairs were live
  (12.0 a day).
- **P(FADED).** By the PREREG's own normal model, P(mean ≤ 0) is 0.067 at full strength and 0.227 at half; a 50/50
  mix gives 0.147, so P(FADED) = 0.70 × 0.147 + 0.30 × 0.5 ≈ 0.25, not 0.22. F056 in `registry/forecasts.csv` stays as
  written (append-only) and is scored as written.
- **Serial dependence.** The seen year's daily portfolio has lag-1 autocorrelation −0.29; its NW t (lag 10) is 5.26
  against an iid t of 4.34. The FINDINGS reports both t's for the window.

### 6. Not adopted
- **Q6-E1 (the block rule, CLAUDE.md "As a block only").** That rule stops a pass from buying money. R535 maps no
  result to money: HOLDS and WEAK change nothing; FADED can only lower the stake the December reads would propose.
  So the rule is not engaged.
