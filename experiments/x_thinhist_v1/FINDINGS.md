# FINDINGS: x_thinhist_v1 (R925). Thin-coin Kraken funding cannot be rebuilt from free candles; the paying half of CARRY_KHL stays untested out of time

PREREG `b993f26f` frozen in 197eec93a after the fit-window calibration and the power step, before any validation-month
statistic or carry P&L; F928-F929 written in the freeze commit. T0 read once by `scripts/x_thinhist_read.py t0`
(written after the freeze, before the read; its sha256 is in `results/t0.json`). T2 by `x_thinhist_read.py t2`
(`results/t2.json`). Post hoc diagnostics by `scripts/x_thinhist_posthoc.py` (`results/posthoc.json`).

## Verdict: NULL. T0 FAIL, the lane stops at T0
**The carry's paying half (the thin coins) cannot be tested out of time with free data.** No proxy built from Kraken's
public 1h trade, mark and index candles tracks the published funding on thin coin-days. The out-of-time trade candles
were not fetched and T1 was not run, as the PREREG requires.

- **T0 (method): FAIL.** Frozen proxy `raw_mark` (rate = clamp(ln(OHLC4 mark / OHLC4 index) / 24, +-0.25%), chosen by
  the lowest fit-window MAE). Validation months 2026-04-01..06-01, thin coin-days (trailing 30-day median Kraken USD
  volume < $250k), 71 coins with at least 20 such days:

| Cell | coin-days | daily corr (G1 >= 0.90) | ME bp/day (G3 \|ME\| <= 1.37) | MAE bp/day | sign of D (G2 >= 0.85) | gate |
|---|---|---|---|---|---|---|
| pooled | 4,089 | **-0.075** | -2.12 | 14.21 | 0.885 | FAIL (G1, G3) |
| tercile 1 (< $19k/day) | 1,442 | -0.173 | -6.09 | 34.48 | 0.813 | FAIL (G1, G2, G3) |
| tercile 2 ($19k-101k) | 1,594 | 0.704 | -0.45 | 3.83 | 0.902 | FAIL (G1) |
| tercile 3 ($101k-250k) | 1,053 | 0.666 | +0.79 | 2.14 | 0.958 | FAIL (G1) |

- The sign of D is right on 88.5% of thin coin-days, but the size is wrong. The P&L depends on the size, and R275's
  rule picks the widest trailing gaps.
- **Step 1 (calibration, fit window 2025-12-17..2026-03-31, before the freeze):** none of the 11 candidates comes
  close. The trade-candle premiums (close, typical price HLC3, high-low midpoint), the volume-gated trade/mark blend
  and the two-factor fit all have pooled daily corr between -0.16 and +0.06. In the affine fits the slope on the trade
  premium is about 0 (-0.003 for the close), so last-trade prices carry no information about the impact mid on these
  books (PREREG table). The trade candles have no trade count. Hours without a trade come back as flat candles with
  volume 0; 70.1% of thin hours traded.
- **Post hoc, every candidate on the validation cells (not decisive):** none passes. The best pooled corr is 0.26
  (affine trade close, MAE 19.8).

## Why it fails (post hoc, validation thin coin-days, `results/posthoc.json`)
- The median coin is tracked: the per-coin daily corr has a median of 0.892, and 49% of the 71 coins reach 0.90
  (`results/t0_coin.csv`). The pooled corr collapses because a few coin-days carry the variance:
  - 8.4% of thin coin-days have at least one hour at the 0.25%/h cap. Without those days the corr is still only 0.40
    (ME +0.05, MAE 3.6).
  - Five coins (NEIRO, KAITO, BRETT, MELANIA, RSR) hold 61% of the absolute error. Their published minus rebuilt mean
    is +117, -138, +66, -10 and +44 bp/day. Without them the corr is 0.46.
  - Pooled within-coin dynamics are dominated by the same coins (demeaned corr -0.03). Coin levels are missed too
    (corr of coin means -0.23).
- On the fit window, the published thin-coin daily rates span -160 to +349 bp/day (1% and 99% quantiles), against
  -90 to +37 for the rebuild. The thinnest tercile's published mean is +12.4 bp/day, against -14.1 rebuilt.
  - The mechanism, as far as the candles show it: on a thin book the impact mid (the average fill of a fixed notional
    on each side) moves when one side of the book empties. The hourly mark candle and the last trades do not see
    that. The extreme funding days are the ones R275's book selects, so a rebuild that misses them cannot price the
    thin-coin carry.

## T2 (label): capacity of the thin coins (daily trade bars only, no funding; `results/t2.json`)
One leg is stake x L / 40 at 1.0699 $/EUR (two accounts, 20 slots). V is the trailing 30-day mean of Kraken's daily
USD volume. Cost = 9.6 bp + 0.076 x 4.4% x sqrt(Q/V), the thin-class fit of `docs/reviews/kraken_capacity_20261223.md`,
against R510's measured 18 bp.

| Window (thin coin-days) | stake, L | leg $ | median Q/V | Q/V > 1% | Q/V > 5% | cost at median, bp |
|---|---|---|---|---|---|---|
| 2024-01-01..2025-12-16 (25,490 coin-days, 89 coins, median V $111k) | 2k EUR, 2x | 107 | 0.10% | 6.1% | 0.9% | 10.6 |
| | 10k EUR, 2x | 535 | 0.48% | 28.4% | 6.1% | 11.9 |
| | 50k EUR, 2x | 2,675 | 2.4% | 86.7% | 28.4% | 14.8 |
| | 50k EUR, 3x | 4,012 | 3.6% | 97.2% | 39.3% | 15.9 |
| 2025-12-17..2026-09-30 (17,517 coin-days, 78 coins, median V $73k) | 2k EUR, 2x | 107 | 0.15% | 15.1% | 3.0% | 10.9 |
| | 10k EUR, 2x | 535 | 0.73% | 42.1% | 15.1% | 12.5 |
| | 50k EUR, 2x | 2,675 | 3.7% | 92.1% | 42.1% | 16.0 |

- 1x cells are in `results/t2.json`. In the thinnest tercile at 50k EUR and 2x the median Q/V is 15.4% (2024-25) and
  23.9% (2026), so a leg is a sixth to a quarter of a day's volume.
- The thin coins were more liquid in 2024-25 than in 2026 (median V $111k against $73k), so capacity is not the reason
  the thin half is untested. Up to 10k EUR a leg is under 1% of a day's volume on the median thin coin-day.

## Forecasts (written at the freeze)
| Id | Event | p | Outcome (resolve row) |
|---|---|---|---|
| F928 | T0 PASS, pooled and in all three terciles | 0.03 | 0 (F930) |
| F929 | T0 PASS and T1 PASS (2x excess over cash, NW t >= 2) | 0.01 | 0 (F931) |

## Read against the program
44 trials (11 calibration candidates, 4 T0 cells, 11 post hoc candidates, 18 T2 cells); program trials 9,787,539.
T0 is a measurement gate with no multiplicity benefit: every candidate fails it, and a corr of -0.075 against a bar of
0.90 is not a near miss.

## Costs (1x, 2x, 3x)
No carry P&L was computed, because T1 was not run. The power step put the 2x pass bar at a mean of about 2.41 bp/day
(MDE80 of the excess over cash 1.82 bp/day over 696 days, `power.json`). R920's liquid half at 7/14/21 bp per leg was
+1.09 / +0.62 / +0.14 bp/day.

## Data
- `data/thin_hist_20261223` (51 MB): 1h trade candles of the 111 CARRY_KHL contracts, candle starts 2025-12-16 22:00 to
  2026-06-01 22:00 UTC. 333 requests, each ending before 2026-06-02, each hashed in `fetch_log.jsonl`. The latest
  candle is 2026-06-01 22:00. `manifest.json` lists the files and `docs/provenance/thin_hist_20261223.json` records
  the folder.
- **Second source:** the hourly trade volume summed per UTC day equals the pool's daily Kraken bar volume on 17,308
  coin-days (median ratio 1.000, 100% within 1%). The rebuild itself was checked against Kraken's own published
  rates; that check is T0.
- **Seam with R920:** the same pipeline on the fit window's liquid coin-days gives daily corr 0.926, ME +0.26 and MAE
  0.73 (R920 validation 0.973).

## Caveats
- Thin coin-days are defined by R920's V* = $250k. The tercile cut points come from the fit window.
- R920's `usd_volume_trailing` fills days before a contract's first daily bar with zero volume. That classes a new
  contract as thin for up to 30 days after listing. It does not affect T0, whose coin-days need published rates.
- T2 was run twice. The first run also counted days before a contract listed (40,269 coin-days, median V $43k). The
  read script now starts each contract 30 days after its first daily bar (25,490 coin-days, $111k). Only the second
  run is reported. T2 is a label and decides nothing.
- Only the n = 24 regime was calibrated, which is the out-of-time regime. The 2026-06..09 months (n = 8) were not used.
- Untried: minute-level mark candles, and any order-book source.
  - Whether charts v1 serves 1m candles for 2024-25 was not checked. At 2,000 candles a request, 166 days take about
    120 requests per contract and tick.
  - A minute rebuild would still miss the impact mid if the mark is not the impact mid. Pooled, the post hoc says it is
    not (demeaned corr -0.03), though the median coin is tracked (per-coin corr 0.89).
  - The impact mid needs book depth. The capacity review read Kraken's public `history/v3` order events for 2026
    windows; whether they reach back to 2024-25 was not checked here. Tardis cryptofacilities data is paid.
- What stays as evidence for the thin half: the in-sample 2026 book (R508) and the forward paper book (R509/R510,
  look 1: 3.97 bp/day net at 1x). Neither is out of time for 2024-2025.
