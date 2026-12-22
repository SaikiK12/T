# Track A campaign summary: cross-venue funding, basis and carry, 2026-12-21

**Result: no survivor.** The three pre-registered lanes R600 (`a_wfcarry_v1`), R601 (`a_cashbasis_v1`) and R602
(`a_levbook_v1`) all fail their frozen gates on the sealed window 2026-09-01..2026-11-30. By the campaign's rule a
forward paper lane is created only for a lane that passes, so **no forward paper lane, recorder script or GitHub
workflow was created**. The carry books still pay on the 2021-2026 history (12-23% a year over the T-bill at 2x cost),
but the history was read by earlier rounds and the sealed quarter did not confirm it. The sealed quarter also has
about 9% power, so these NULLs do not show that the carry stopped paying.

Commits on branch `kiro/edge-campaign-1`: data 23a59b93f, PREREG freeze 137d04216, R600 6960fe726, R601 54ddfaa10,
R602 ed1f2cfe7, and this summary.

## 1. Data acquired

Funding and daily bars for every perp venue reachable from this host, window [2021-01-01, 2026-12-01), from
`data/allvenue_funding/report.json`. Gate, KuCoin, dYdX and MEXC are restricted to bases that have a Binance perp,
because their long tail is a reserved sample (`docs/GATES.md`).

| Venue | Contracts | Funding settlements | First funding | Limit or note |
|---|---|---|---|---|
| Binance USD-M perps | 935 | 2.92M | 2021-01-01 | data.binance.vision archive (fapi blocked, HTTP 451) |
| Binance spot | 794 | bars only | 2021-01-01 bars | |
| OKX perps | 634 | 1.40M | 2021-08-31 | delisted funding from monthly zips; bars of live contracts only |
| OKX spot | 504 | bars only | 2021-01-01 bars | live listings only |
| OKX EEA X-Perps | 171 | 62k | 2026-09-15 | the ~3 months the API serves |
| Bitget | 922 | 257k | 2026-09-22 | ~200 most recent settlements per contract |
| Gate | 896 | 3.33M | 2021-01-01 | Binance-listed bases only |
| MEXC | 497 | 1.29M | 2025-06-30 | API starts 2025-04-27 |
| KuCoin | 676 | 1.97M | 2021-01-01 | Binance-listed bases only |
| dYdX | 231 | 4.44M | 2023-10-26 | Binance-listed bases only |
| Kraken perps | 195 | 1.43M | 2025-12-17 | hourly funding, last year only |
| Kraken spot | 623 | bars only | 2024-12-31 bars | last 720 days only |
| Lighter | 256 | 1.79M | 2025-01-17 | |
| Hyperliquid | 588 | 6.46M | 2023-05-12 | complete: main dex and every HIP-3 dex, delisted included |
| Deribit | 160 | 891k | 2022-03-10 | current listings only |
| Bitfinex | 76 | 45k | 2025-01-01 | complete for a bounded window (63 contracts from 2026-06-01) |
| Bybit | none | none | | **not obtainable**: HTTP 403 on every API domain; public.bybit.com has trade tapes but no linear funding |

- **Panel:** `data/allvenue_funding/panel_funding_hourly.parquet` (283 MB), `panel_bars_daily.parquet` (148 MB) and
  `panel_identity_guard.csv` (8,158 contract rows). The identity guard compares each contract's price with its Binance
  reference and dropped 116 failures (dYdX 38 plus 72 noisy, Kraken spot 22, Lighter 11, Binance spot 9, Gate 8, OKX 7,
  Hyperliquid 7, the rest 4 or fewer).
- **Dated futures** (`data/allvenue_funding/dated/<venue>/`, one parquet per contract plus `contracts.csv`): Binance
  USD-M 52 contracts (48 expired), Binance coin-margined 205 (200 expired), Deribit 740 probed (601 expired, 18 live,
  121 without data), Kraken 1,368 probed (351 expired, 8 live), OKX 24 live only. **OKX expired dated futures are not
  available**: OKX refuses candles of settled contracts (code 50047).
- **Order books** (`data/allvenue_books/2026-12-21/{1959,2030,2058,2129}.parquet`, about 6.2k rows each): best bid
  and ask, half-spread and walk-the-book cost per side at $1k, $10k, $50k and $250k, with 24h volume. Three of the four
  snapshots are at least 30 minutes apart. Gaps: **Binance USD-M perp books are blocked (HTTP 451)**, so Binance perp
  costs are proxies from OKX, Bitget and Gate; Bybit is blocked (403); **dYdX has only 20 active markets** (276 are in
  FINAL_SETTLEMENT), so it has 20 book rows; Hyperliquid's l2Book returns 20 levels only; 535 of 731 listed Binance
  spot pairs had a book.
- **Provenance:** [`docs/provenance/allvenue_funding.json`](../provenance/allvenue_funding.json) (excludes the raw zip
  caches and `dated/`), [`docs/provenance/dated.json`](../provenance/dated.json) and
  [`docs/provenance/allvenue_books.json`](../provenance/allvenue_books.json).
- **Scripts:** `scripts/fetch_allvenue_funding.py`, `scripts/fetch_dated_futures.py`,
  `scripts/snapshot_allvenue_books.py`, with the identity and fee table in `lab/allvenue.py` (fees read 2026-12-21,
  source URL per row).

One evening's books stand in as the cost model for all of 2021-2026. That is optimistic for early years and thin
legs, and the review returns to it in section 5.

## 2. The three lanes

All three were frozen together in commit 137d04216 before any statistic. The sealed window is 2026-09-01..11-30
(91 days), the hurdle is the 3-month T-bill (DTB3, 3.32% a year over the history rows, 4.02% over the sealed rows),
and the gate runs at 2x cost. Program trials after R600-R602: 9,785,988.

### R600 `a_wfcarry_v1`: walk-forward perp-perp design-gap carry. Verdict NULL
PREREG: [`experiments/a_wfcarry_v1/PREREG.md`](../../experiments/a_wfcarry_v1/PREREG.md) (sha256 04fc6d52...).
Findings: [`experiments/a_wfcarry_v1/FINDINGS.md`](../../experiments/a_wfcarry_v1/FINDINGS.md).

Each Monday the book ranks every cross-venue pair by its trailing funding differential over L days and holds the top
K. Six cells: L in {7, 14, 30}, K in {10, 20}. None passes on the sealed window. The lead cell, chosen on history, is
L30 K10.

| Cell | History 1x | History 2x | History 3x | Sealed 1x | Sealed 2x | Sealed 3x | Sealed 2x excess | Sealed p |
|---|---|---|---|---|---|---|---|---|
| L7 K10 | 16.09 | 10.13 | 4.18 | -524.9 | -538.2 | -551.5 | -542.2 | 0.755 |
| L7 K20 | 13.86 | 8.62 | 3.37 | -259.0 | -270.1 | -281.2 | -274.1 | 0.802 |
| L14 K10 | 18.79 | 15.25 | 11.72 | 24.42 | 16.09 | 7.76 | +12.07 | 0.136 |
| L14 K20 | 13.14 | 9.94 | 6.74 | 16.85 | 9.13 | 1.41 | +5.11 | 0.183 |
| **L30 K10 (lead)** | 18.22 | **16.29** | 14.36 | 2.36 | **-2.94** | -8.24 | **-6.96** | 0.947 |
| L30 K20 | 13.86 | 12.19 | 10.53 | 2.71 | -2.16 | -7.04 | -6.19 | 0.962 |

Net % a year. The per-cell bar is p <= 0.0083 (0.05/6). On history five of six cells pass (lead NW t 5.05). In every
cell the sealed leave-two-pairs-out mean is negative: what the sealed quarter earned came from two assets. The L7
cells' sealed loss comes from one engine flaw (section 3); without it they still fail (L7 K10 p 0.154).

### R601 `a_cashbasis_v1`: spot-perp cash-and-carry (book A) and dated basis (book B). Verdict book A NULL, book B NULL
PREREG: [`experiments/a_cashbasis_v1/PREREG.md`](../../experiments/a_cashbasis_v1/PREREG.md) (sha256 3961e5e1...).
Findings: [`experiments/a_cashbasis_v1/FINDINGS.md`](../../experiments/a_cashbasis_v1/FINDINGS.md).

Book A is long spot and short perp on the pairs with the highest trailing funding; book B is a dated future against
the same venue's perp when the basis gap exceeds the round trip.

| Cell | History 1x | History 2x | History 3x | Sealed 1x | Sealed 2x | Sealed 3x | Sealed 2x excess | Sealed p |
|---|---|---|---|---|---|---|---|---|
| A L7 K10 | 18.95 | 16.33 | 13.70 | 2.70 | -13.92 | -30.53 | -17.94 | 0.942 |
| A L7 K20 | 16.40 | 14.23 | 12.07 | 5.97 | -5.70 | -17.37 | -9.72 | 0.946 |
| **A L30 K10 (lead)** | 27.25 | **26.61** | 25.96 | 6.29 | **1.95** | -2.40 | **-2.08** | 0.657 |
| A L30 K20 | 20.19 | 19.46 | 18.73 | 0.03 | -3.96 | -7.95 | -7.99 | 0.986 |
| B L7 K5 | 3.08 | 1.99 | 0.90 | -0.07 | -0.63 | -1.19 | -4.65 | 1.000 |
| **B L30 K5 (lead)** | 3.13 | **2.52** | 1.91 | -0.18 | **-0.54** | -0.91 | **-4.57** | 0.998 |

Book A's lead cell passes on history (excess +23.3% a year, NW t 6.81) and made 1.9% a year on the sealed quarter,
below the T-bill. By year it earned 41.9% (2021), 0.1% (2022), 21.8% (2023), 68.9% (2024), 12.4% (2025) and 10.3%
(2026 to August): the carry pays in bull-market funding years and fades from 2025. Book B is a near-cash book that
holds about 2 of 5 slots and never beats the T-bill, even on history.

### R602 `a_levbook_v1`: leverage, sizing and capacity. Verdict LEVER_NONE
PREREG: [`experiments/a_levbook_v1/PREREG.md`](../../experiments/a_levbook_v1/PREREG.md) (sha256 ec3168d3...).
Findings: [`experiments/a_levbook_v1/FINDINGS.md`](../../experiments/a_levbook_v1/FINDINGS.md).

Inputs: B1 = R600 lead, B2 = R601 book A lead, B3 = R601 book B lead, each rebuilt to the published number. None of
the 12 variants counts.

| Book | Stake or leverage | History %/yr | History liquidations | Sealed %/yr | Sealed excess | Sealed liquidations |
|---|---|---|---|---|---|---|
| B1 | 1x, $10k | +15.19 | 4 | -2.91 | -6.93 | 0 |
| B1 | 2x | +3.22 | 63 | +2.30 | -1.73 | 2 |
| B1 | 3x | -12.63 | 172 | +38.81 | +34.78 (p 0.127) | 6 |
| B2 | 1x, $10k | +24.84 | 3 | -0.85 | -4.87 | 0 |
| B2 | 3x | +22.54 | 60 | +7.37 | +3.35 (p 0.346) | 2 |
| B3 | 1x, $10k | +2.52 | 0 | -0.54 | -4.57 | 0 |
| B1 | sized (shrunk Kelly) | +18.49 | 9 | -7.25 | -11.27 | 0 |
| B2 | sized | +26.13 | 5 | -0.94 | -4.97 | 0 |

Leverage is ROE on margin with daily collateral resets (`iso_daily`). Leverage ruins the books on history (B1 at 2x:
63 liquidations, a 74% drawdown). The sealed gains at 3x and 5x come from liquidations cutting losing pairs early,
with 6 to 18 liquidations in 91 days, which the rule excludes. Shrunk-Kelly sizing with a liquidation cap lands at
1.0 to 1.3x for B1 and B2. Capacity on the sealed window: B1 none, B2 $50k on 2 trades (noise), B3 none. Even 1x
isolated legs liquidate on days when an alt moves 100% or more (B1: 4 legs on history).

### EEA subset (what a French resident can trade)
Both legs on OKX EEA X-Perps, Kraken, Hyperliquid, Lighter, dYdX or Deribit, with Kraken spot for book A:

- R600: net +1.3 to +3.0% a year at 2x on history; **below the T-bill in every cell, history and sealed** (best sealed
  excess +0.13% for L14 K20, p not significant).
- R601 book A: below the T-bill in every cell on both windows (best: L30 K10 sealed +3.8% a year, excess -0.2%). Kraken's
  40 bp spot taker fee eats the carry.
- R601 book B: history +0.1 to +0.3% a year, sealed -0.5 to -0.6%.

Re-chosen weekly at measured cost, cross-venue carry does not pay an EEA trader more than T-bills.

### Placebo and power
- **Placebo:** within-date shuffles of the ranking scores (100 per window). R600's real ranking beats all 100 shuffles
  on both windows (sealed: -0.81 bp/day real against a -10.02 placebo mean). R601 book A beats 100% on history and 99% on
  the sealed window. The ranking carries information: random eligible pairs lose about 10 bp a day to costs, blowouts
  and adverse funding. It is not enough to clear the T-bill on the sealed quarter.
- **Power:** R600's PREREG futility screen gives about **9% power on 91 sealed days** at 1.2 bp a day of true excess;
  80% power needs about 910 days. A NULL here means the newest quarter did not confirm the carry at this bar. It
  does not mean the carry died.

## 3. Engine flaw in `lab/xfund_v2.py`: reused tickers keep dead legs open

`lab/xfund_v2.py` closes a pair when a leg stops trading, and it finds that day as the leg's last trading day in the
whole file. When a venue reuses a ticker, that last day moves years forward and the dead pair is never closed.

- **Case:** both R600 L7 cells entered NUUSDT long Binance, short Gate on 2022-02-14 (NuCypher). Both contracts stopped
  trading days later. Gate reused `NU_USDT` for a Nu Holdings stock perp (about $15) from 2026-10-19, and Binance
  relisted `NUUSDT` in 2026-11. The pair stayed open across 1,707 untraded days. When Gate's new contract printed
  $14.67 against an entry of $0.52, the short leg lost 27.5 units of notional in one day before the blowout exit fired.
  The identity guard passed both contracts because their 2021-22 overlap matched.
- **Measured effect:** R600 L7 K10 sealed went from +10.6% excess without the pair to -542.2% with it, L7 K20 from +2.3%
  to -274.1%. Other stale holds (30 or more untraded days) are 1 to 4 trades per cell, -0.26 to -1.47 units in total.
  R601 has one (CAKE, Binance spot against dYdX, 2025-03..06, -0.25 units of history, none sealed). The R600 lead cell
  L30 K10 and R602 are unaffected. **No verdict changes with or without the flaw.**
- **Fix:** `lab/xfund.py` and `lab/xfund_v2.py` are hashed inputs of frozen lanes, so the fix must ship as a new module
  (`lab/xfund_v3.py`): close a pair after a fixed number of untraded days, and recheck identity after every gap.

## 4. Deviation: Binance coin-margined `BNBUSD_` contracts keyed as `X:BN`

`scripts/fetch_dated_futures.py` (`fetch_binance`, line 160) picks the quote as the first of USDT, BUSD, USDC, USD that
ends the pair name. `BNBUSD` ends in `BUSD`, so it reads base `BN`, quote `BUSD`, and the 24 `BNBUSD_` rows of
`data/allvenue_funding/dated/binance_cm/contracts.csv` carry asset `X:BN`. R601 matched them by hand to the BNBUSDT perp,
the same asset, as its PREREG asks (BNB added +0.29 units to book B's history).

The parsing was **not fixed** in this campaign: `contracts.csv` is a hashed input of R601's PREREG
(`experiments/a_cashbasis_v1/PREREG.md`, hash 56d5638c...), and rerunning the fetcher would change a frozen file. A
later fetch into a new folder should test the longest quote match against the known coin-margined bases (for example
`BNB` with quote `USD`) before trying `BUSD`.

## 5. Tests and checks

| Check | Result | Baseline |
|---|---|---|
| `tests/test_allvenue.py` (20), `test_run_a_wfcarry.py` (15), `test_run_a_cashbasis.py` (12), `test_run_a_levbook.py` (8) | all pass | new |
| `python -m unittest discover -s tests -t .` (3,920 tests, run after this summary) | 4 failures + 2 errors, all baseline | test_doc_indexes, test_forward_xfund_bfx, test_forward_xfund_dhl, test_run_pendle_pt_fix, 2 openssl errors (m090) |
| `python -m lab check --suite fast` (3,880 tests) | 1 failure + 2 errors | same: test_doc_indexes and the 2 openssl errors |
| `scripts/frozen_inputs_check.py`, `scripts/append_only_check.py`, `scripts/catalog.py --check` | pass | pass |
| `scripts/check_doc_links.py --max 3` | 3 broken links, all in `docs/reviews/room_20261208/audit_docs.md` | same |

The test_doc_indexes failure is an older unindexed page (`docs/methods/preannouncement.md`), not this summary.

`test_forward_xfund_bfx`, `test_forward_xfund_dhl` and `test_run_pendle_pt_fix` depend on the date and on journals
filled by the hourly bots; they also fail on the clean base commit 7807f4ec5 (checked in a temporary worktree during
the data step). This summary is indexed in README.md section 7 so it adds no doc-index failure.

## 6. What the numbers say and the next campaign

What the numbers say:

1. The ranking is real. It beats every placebo on both windows, and the history clears the T-bill with NW t 5 to 7.
2. The excess is regime-dependent: large in 2021 and 2024, near zero in 2022, smaller from 2025. The sealed quarter
   looks like the 2025-2026 regime.
3. Cost is first order. On the sealed window each extra 1x of cost takes 5.3% a year from the lead cell L30 K10 and
   8.3% a year from L14 K10. At zero cost, extrapolated, the lead cell would have made about 7.7% a year on the sealed
   window, 3.6% over the T-bill, still far from significant on 91 days.
4. The EEA subset is below the T-bill everywhere, so a French resident has no trade here today.
5. Leverage does not help, and sizing lands at 1.0 to 1.3x.

Candidates weighed:

- **(a) A new pre-registered forward paper lane on R600's never-tested-venue-pair L14 K10 cell.** On the sealed window
  it made +17.6% a year over the T-bill (NW t 1.41, p 0.068 against the 0.0083 bar, leave-two-pairs-out -0.07 bp/day).
  This is the only fresh-sample number in the campaign near a signal. It is also the best of 18 subset cells, so the
  +17.6% is inflated by selection. If the true excess equals the sealed estimate (about 4.8 bp a day), a single forward
  lane at one-sided alpha 0.05 needs about 280 days for 80% power. If it equals that subset's history excess (+7.9% a
  year), it needs about 1,400 days.
- **(b) `lab/xfund_v3.py` with the reused-ticker exit fix.** Needed, but it changes no verdict: the lead cells are
  unaffected. It is a correctness fix, not an edge.
- **(c) Regime gating (M550).** The by-year pattern invites it, but the history holds about two bull regimes. A gate
  fit on them is one more in-sample fit on seen data and adds trials to a program already at 9.8M.
- **(d) Maker-entry legs (R497 Gate, R513 Kraken passive entry).** Point 3 shows that even zero cost leaves the lead
  cell short of significance on the sealed window, and maker routes exist on only a few venues.
- **(e) Recording books forward.** It fixes the cost model (today's books applied to 2021) but produces no verdict by
  itself.

**Recommendation: (a), the forward paper lane on the never-tested L14 K10 book.** The history question is settled
(it pays in sample); the open question is whether it still pays now, and only unseen forward days can answer that.
Every other candidate re-fits the same seen history. The lane should be registered as a new round in the R603-R649
block with R600's L14 K10 rule copied verbatim, restricted to the never-tested venue pairs whose public funding a
GitHub-hosted runner can reach (OKX, Bitget, Deribit, Bitfinex and dYdX legs; Binance fapi and Bybit block US IPs, so
Binance legs come from the data.binance.vision archive with a day's lag). It should be scored by `lab.gate.go_real`
after a minimum stated in the PREREG (at least 280 scored days, from the power figure above). Two parts of (b) and (e)
come with it at no extra cost, because a forward recorder has to do them anyway: close a pair after a fixed number of
untraded days, declared before the first forward day, and record each day's live book cost per leg so the forward P&L
uses measured costs rather than today's books applied to history. The lane cannot pass before late 2027 at the
earliest. That is the cost of a fair test at this effect size.
