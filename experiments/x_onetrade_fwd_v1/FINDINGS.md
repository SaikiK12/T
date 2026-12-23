# FINDINGS: x_onetrade_fwd_v1 (R922), design only

**Status: RUNNING / PENDING.** No result exists. This lane is read once, **on or after 2027-06-30T01:00Z**. Nothing
before that date is a result, and no row of the window has been fetched or read.

Pour le propriétaire : on a figé aujourd'hui un test qui vérifiera le 30 juin 2027, sur des données que personne n'a
encore vues, si acheter les contrats One Trading et vendre les mêmes sur Hyperliquid rapporte plus que le placement
sans risque (1,13 point de base par jour) après des frais doublés ; d'ici là, il n'y a rien à faire et aucun argent
n'est engagé.

- **Frozen:** PREREG sha256 `bb1c9b1f…`, commit 0c447bd7f, before any row of the window exists. Forecasts F908-F911
  written at the freeze. Method M1278 (REGISTERED, rid R922). Lane family `carry`. 2 trials.
- **Read:** `python scripts/onetrade_fwd_fetch.py`, then `python scripts/run_x_onetrade_fwd.py read`. Both refuse to
  run before 2027-06-30T01:00Z and once `results/.read_started` exists; the reader refuses any row outside the window.
  Output: `results/read.json`, `read_book.csv`, `read_trades.csv`; data in `data/onetrade_fwd_20270630/`.
- **Known-answer tests:** `tests/test_x_onetrade_fwd.py` (12 tests: design rates, cost units, gap sign and full-day
  mask, net formula, week-clustered SE by hand, the T1 rule, fetch and read guards, and the read end to end on a
  synthetic 40-interval window with a hand-computed net and design share).

## Design (the PREREG is the authority)
| | |
|---|---|
| Window | rows stamped 2026-12-24 00:00:01 .. 2027-06-30 00:00 UTC; 188 intervals; no earlier row (R566's months, the seen archive) is read, so the book warms up inside the window (first eligible day 2027-01-14) |
| Universe | R878's 10 One Trading USD dated futures with a Hyperliquid perp: BTC ETH XRP SOL LTC SUI TAO DOGE LINK ADA |
| Book | R275's rule, `lab.xfund_v3.Book`, L14 days, entry 5%/yr, exit below half, K = 3, 1x capital (2K legs) |
| Costs per leg-side | fees only: One Trading tier-0 taker 20 bp, Hyperliquid 4.5 bp, mean 12.25 bp (1x); 24.5 (2x); 36.75 (3x); R878's 7/14/21 grid reported for comparison |
| T1 (decisive) | 2x net minus cash 1.13 bp/day > 0 with NW t (lag 10) **and** week-clustered t >= 2: PASS -> CONFIRMED, FAIL -> NULL; INCONCLUSIVE under 120 scored days or 5 coins |
| T2 (label) | design share: the book's funding with One Trading at r = 1.07 bp/day (4%/yr, its formula with zero premium inside the dead zone) and Hyperliquid at its 3.0 bp/day floor, over the book's settled funding |

## What the numbers before the read say (seen data, decides nothing)
- Power (`power.json`, from R878's seen gate-0 book, 233 days): MDE80 of the 2x excess over cash is 1.21 bp/day over
  167 scored days, i.e. a 2x net of 2.34 bp/day. Gate 0's book at 24.5 bp per leg-side would sit 1.64 above cash
  (power 0.97); half of that gives power 0.47.
- The design gap is -1.93 bp/day per pair (1.07 against 3.0). A book that earned only it would make 0.96 bp/day of
  capital before costs and 0.67 after one round trip per slot at 2x: **under cash**. T1 passes only if a flow gap on
  top of the design gap persists. R566 saw One Trading's discount inside its flat zone in 2026-10..12 (cited by R878;
  not opened here).
- M1278's "interest about 2.4%/yr at the modal settlement" is the closed EUR perps' rate (R878's pooled mode 1.083e-5
  per 4 h occurs only on BTC/ETH/XRP_EUR_P); the USD contracts settle at r(4%) about half the time since 2026-04
  (BTC 51%, ETH 65% of settlements within 1% of r).

## Limits
- One Trading's per-market R, β and τ are not published as numbers; R = 4% is read from settlements. XRP, SOL and
  DOGE settle under r most of the time (a lower R or a lasting discount); T2 reports the per-coin share at r.
- Fees only: no One Trading book, fill or depth was read. Two-venue margin, transfers and liquidation are not
  modelled. Access from France comes from One Trading's Countries API (R878 T0), not a register.
- A 188-day window with a 21-day warm-up and forced closing legs; the venue may stop serving rows (INCONCLUSIVE).

## Program
- 2 trials. Forecasts: F908 T1 PASS (p 0.20), F909 2x net > 0 (0.70), F910 design share >= 0.5 (0.55),
  F911 G <= -2.93 bp/day (0.35). Their resolve rows come with the read.
- Read the result against `registry.program_trials()`.
