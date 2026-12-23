# FINDINGS: x_euperps_v1 (R878), gate 0 and feasibility

**Status: RUNNING / PENDING.** Gate 0 (T1) is reported and decides nothing. The decisive test T2 (Bitstamp against
Hyperliquid, forward 2026-10-01..2027-06-30) is read once from 2027-07-01 by `scripts/run_x_euperps.py read`.

- **Frozen:** PREREG sha256 `d0e01987…`, commit 8d71077c6, before any funding statistic of Bitstamp or One Trading.
  Disclosed before the freeze: six BTC/USD-PERP settlements printed by the endpoint probe, the row counts, and a
  Kraken - Hyperliquid power calibration.
- **Run:** `python scripts/run_x_euperps.py gate0` → `results/gate0.json`, `gate0_coins.csv`, `gate0_books.csv`.
  Post hoc checks: `python scripts/x_euperps_posthoc.py` → `results/posthoc.json` (labelled post hoc below).
- **Data:** `data/euperps_20261223/` (665 files, every request bounded before 2026-10-01, sha256 per response in
  `fetch_log.jsonl`; `docs/provenance/euperps_20261223.json`). Hyperliquid and Kraken from `data/allvenue_funding`
  with a pyarrow filter `t < 1790812800000`.

## Prior work I found after the freeze (read it with this lane)
The other session's R566 `experiments/eu_carry_v1` (M577) already fetched One Trading and Bitstamp history
(`lab/eu_perps.py`), and on 2026-12-22 read their rows of **2026-10-01..2026-12-21**: the One Trading - Bitstamp pair
was NULL because "both sides of the rent closed" (One Trading's discount went inside its 5 bp flat zone, Bitstamp's
premium fell; its FINDINGS, table "Why"). Two consequences:
1. T2's window is not blind for the lab on its first 82 days. The PREREG's "not seen" list is true for this unit only.
   T2 stays as frozen; its last 191 days (2026-12-22..2027-06-30) are unseen by anyone.
2. The One Trading gap below is a seen-data result that R566 shows shrinking after September 2026.
I did not open R566's result files (they hold October-December rows).

## T0, feasibility (static facts; `t0_feasibility.json`, URL, UTC and sha256 per source)
| | Bitstamp by Robinhood | One Trading | Coinbase EU |
|---|---|---|---|
| Product | perpetual, linear, USD; 17 crypto + 7 market-hours perps | five-year dated futures with funding (expiry 2031-04-20); EUR perps closed | perpetual-style 5-year futures, hourly funding, daily settlement |
| Funding | every 8 h (00/08/16 UTC); premium beyond about 1 bp, no interest term (M577); 42% of seen settlements exactly 0 | every 4 h; time-weighted premium + clamp(r' - P̄, ±β), cap τ (methodology doc); premium beyond 5 bp, r 4%/yr (M577); settled rule halved 2026-09-24 12:00 UTC (R566) | hourly; no interest term in the US rule (room note, page 403 here) |
| Not applied | outside index publishing hours (trading information 1.5): the market-hours perps; the 17 crypto perps are 24/7 | n/a (equity minutes count as zero premium when the market is closed) | not read |
| Fees (EEA retail) | maker -0.5 bp, taker 1.5 bp | futures tier 0 maker 10 bp, taker 20 bp | from 2 bp plus exchange/clearing fees |
| Leverage | 10x on BTC/ETH | up to 10x | up to 10x BTC/ETH, 4-5x others |
| France | EU retail since 2026-04-09 (blog); no register checked | Countries API: FR allowed, retail DATED_FUTURE | blog names France |
| History API | `funding_rate_history`, at most 30 days per request, limit <= 100, full history (from 2025-02-21) | `funding-rate/history`, public, from >= 2024-01-01, `to` exclusive, <= 366 days | Coinbase Derivatives Exchange REST needs API keys: not called |

## T1, gate 0 (seen rows < 2026-10-01)
D = venue minus Hyperliquid funding, bp/day of notional, full days only.

| | Bitstamp | One Trading |
|---|---|---|
| Coins, coin-days, window | 14, 4,848, 2025-02-23..2026-09-30 | 10, 3,165, 2025-03-28..2026-09-30 |
| G = day mean of the cross-coin mean D (NW t) | **+0.15 (0.03)** | **-6.13 (-6.97)** |
| Mean \|D\|; mean of \|coin means\| | 7.43; 2.82 | 8.95; 8.15 |
| Coins with a negative mean | 11 of 14 (BTC +7.10, TAO +5.39, SOL +0.47) | 10 of 10 (-4.65 BTC .. -12.53 LTC) |
| Persistence: median coin AR(1); mean sign run | 0.73; 6.6 days | 0.28; 5.7 days |
| Kraken on the same coin-days: G; \|D\|; AR(1); run | -1.08; 2.55; 0.41; 3.5 days (3,482) | -1.14; 2.16; 0.40; 3.4 days (2,535) |
| R275 book (K 3): days from | 474 from 2025-06-13 | 233 from 2026-02-09 |
| Net 1x / 2x / 3x, bp/day of capital (NW t) | +1.49 (5.59) / **+1.28 (4.67)** / +1.07 (3.70) | +3.02 (10.0) / **+2.92 (9.11)** / +2.82 (8.14) |
| Net at venue taker fees only | +1.61 (6.04) | +2.94 (9.35) |
| Funding part; trades; mean hold; short the venue | 1.77; 21; 57 days; 43% | 3.14; 5; 140 days; 0% |
| Halves of the 1x net; top-10-day share | 0.72 / 2.25; 24% | 3.02 / 3.02; 8% |
| MENDELEEV2's falsifier | **hit** on the pooled \|G\| < 1; not hit on the coin means or the book | not hit |

- Against cash (1.13 bp/day) and the stake bar (1.52): Bitstamp's 2x book is above cash and below the bar; One
  Trading's is above both, on 233 days that end in September 2026.
- Bitstamp retail-launch label (frozen): before 2026-04-09 G +0.38 (t 0.06), |D| 9.75; from 2026-04-09 G -0.40
  (t -0.50), |D| 5.02, coin means 2.63, AR(1) 0.75. Retail flow did not create a common-sign gap.
- **Post hoc, listing phase:** Bitstamp's BTC printed 33 settlements above 0.5% per 8 h in its first weeks
  (2025-03-06..11, up to 13.6%). Without each coin's first 30 days, G is -4.02 (t -2.23) and 12 of 14 coin means are
  negative (TAO +7.38). The frozen G sign (+) comes from those prints.
- **Post hoc, second price source:** One Trading's 00:00 mark sits 5.6 bp under Hyperliquid's close (median of coin
  means), which agrees with its funding sitting under Hyperliquid's. Bitstamp's daily close is 0.5 bp under
  (median), and the close premium hardly tracks D (median correlation 0.03); BTC's mean close premium is -702 bp from
  the same launch weeks.

## T3, what makes a gap persistent (descriptive)
| Venue | Funding design | Interest floor | Interval | Index | Clients | Depth | Gap to HL, persistence |
|---|---|---|---|---|---|---|---|
| Kraken (CARRY_KHL; R508, R894, R895, R865) | premium, no interest term | none | 1 h | Kraken's constituent index | EEA-regulated, thin alt books | thin (R865: dislocated for 60 min) | -1.1 on these coin-days; AR(1) 0.41, runs 3.5 d |
| OKX Europe X-Perps (R443 FINDINGS, cited) | perp rule with interest term | 0.03%/day, like HL's (room note) | 8 h | OKX index | EEA-regulated | n/m | flips within about a week: mean hold 7.7 d, 48/42 entries by side |
| Bitstamp | premium beyond about 1 bp | none (42% zero settlements) | 8 h | median of index providers | institutions from 2025-02, EU retail from 2026-04-09 | median coin $0.91M/day traded (BTC $7.7M, PAXG $40k) | coin-specific, both signs; AR(1) 0.73, runs 6.6 d |
| One Trading | time-weighted premium, clamp, cap, 5 bp flat zone | r about 4%/yr (M577); rule halved 2026-09-24 (R566) | 4 h | ONEX index | EU retail (FR) and professional; Revolut X from 2026-12-09 | n/m | -6.1, every coin; AR(1) 0.28, runs 5.7 d |

Reading, not a decision: the two gaps whose sign held (Kraken, One Trading) are on venues without Hyperliquid's
10.95%/yr floor and whose local books traded at a discount. OKX, which carries the same floor as Hyperliquid, had a
gap that flipped weekly. The floor gap fixes the sign; local flow sets the size, and R566 shows that size can close
within a quarter.

## Limits
- Seen data; survivor universe (venue lists of 2026-12-23); K 3 slots on 14 and 10 coins.
- Prices: Bitstamp daily closes, One Trading 00:00 marks with volume set to 1, so freshness is assumed. No fills,
  books or impact were measured (live books are rows after the cut); costs at 1x/2x/3x are assumptions.
- Bitstamp's clamp and cap were not read (pages behind an Incapsula wall).
- The frozen T2 sign condition uses gate 0's G sign (+), set by BTC's launch prints. If the forward G is negative, the
  gap leg fails by sign and T2 can reach PARTIAL at best (through the book leg).
- Two-venue margin and transfers are not modelled. Access from France is read from the venues' pages, not a register.

## Program
- 6 trials (PREREG). Forecasts: F386 (|G| >= 1, p 0.6) resolves 0 by F389; F387 (2x book > 0, p 0.4) resolves 1 by
  F390; F388 (T2 CONFIRMED, 0.12) and F391 (T2 CONFIRMED or PARTIAL, 0.3) are open.
- Read the gate-0 t values against `registry.program_trials()`: nothing here is a result before T2.
