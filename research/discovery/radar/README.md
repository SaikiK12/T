# Radar: venues, listings, funding designs and live gaps

A weekly monitor written on 2026-12-22 (RADAR unit, branch `kiro/w3-radar`). It is not a test: it registers no
round id and no lane, and it decides nothing. Its job is to spot the next funding design gap early, before it
compresses. The Kraken + Hyperliquid gap compressed within nine months (cross-coin sd 29.6 -> 9.0 bp/day,
[kraken_who_pays](../../../docs/reviews/kraken_who_pays_20261222.md)). A carry result keeps about 18% of its in-sample
level ([truth_math](../../../docs/reviews/truth_math_20261222.md)).

Code: [scripts/radar.py](../../../scripts/radar.py). Known-answer tests: [tests/test_radar.py](../../../tests/test_radar.py).
Workflow: [.github/workflows/kiro-radar.yml](../../../.github/workflows/kiro-radar.yml), Mondays 06:23 UTC and by
hand. **It only starts running after the owner merges PR #107**, which brings the script and the workflow to the
default branch. Until then, run it by hand:

```sh
python scripts/radar.py scan      # about 6 min cold, 30 s from the same day's cache (.cache/radar/<day>/)
python scripts/radar.py report    # writes <YYYY-MM-DD>.md from scan.json (--name for another stem)
python scripts/radar.py history --long orderly --short extended   # served history of one venue pair, basket + power
```

## What it scans
1. **Venue discovery.** It ranks perp venues by DefiLlama derivatives volume. That endpoint became Pro-only
   (HTTP 402 on 2026-12-22), so the radar records the refusal and ranks by DefiLlama's free open-interest overview
   (perp categories only) and CoinGecko's derivatives exchanges. It flags venues new to the top 100, or up at least
   10 places and at least by half, since the last state. On the first run it flags the top-40 venues the lab does not
   know. For each flagged venue it probes a public funding endpoint (`PROBES` in the script) and records the HTTP status,
   whether a funding field appears, the design if `lab/funding_math.py` documents it, and the access note.
2. **Live funding scan, allowed series only.** OKX (global), Bitget, Aster, dYdX and Deribit, and since the NEWVENUES
   unit (2026-12-22) Extended, Pacifica, ApeX Omni, Orderly, Aevo and Paradex, for every coin listed on at least two
   of them. Paradex funding accrues through an index, so the radar reads the index at each UTC midnight (one request
   per day and market, at most 100 markets a run) and differences it. Pacifica is throttled to one request per 1.5 s. For each venue pair and coin it computes:
   - the 7- and 14-day mean of (short venue's funding - long venue's funding), in bp/day per unit notional of one leg;
   - the share of positive days over the 14 days;
   - the net after a round trip of both legs (taker fee twice per leg plus the $1,000 buy and sell book walks)
     amortised over a 14-day hold, at 1x, 2x and 3x cost.

   Fees come from `lab/allvenue.py` (Aster 0/4 bp, `experiments/xfund_kaster_v1/PREREG.md:105`; the six new venues'
   entry-tier fees from their fee pages, in `FEE`). Walks come from
   `data/allvenue_books` (2026-12-21) when present, or a fresh book snapshot for the 25 best candidates. A leg-side
   with no book costs 21 bp. The candidates' fresh books are also walked at $10,000. A pair passes ("gem") when its net is above 3 bp/day and at least 70% of its days are
   positive, and the two contracts' prices agree within 5% (after a 1000x multiplier).
3. **New listings** on the allowed venues in the last 30 days: the first week's funding (mean bp/day and to which
   side it is paid).
4. **Design and terms.** Interest term, cap, interval and fees by contract, compared with `lab/funding_math.py`
   and with the last state. The listing and spec facts of the denylisted venues (Kraken, Hyperliquid main and HIP-3
   dexes, Gate, KuCoin, MEXC, Lighter, OKX EEA X-Perps) are recorded too. It also writes the census
   [venues.csv](venues.csv): products, France/EEA access, AMF leverage cap applicability, fees, funding design,
   collateral yield ([terms.csv](../../../docs/reviews/eea_yield_20261222/terms.csv), read only), date and source.
5. **State.** [state.json](state.json) holds the ranks, listings and design of the last run, so 'new' means new
   since then. [scan.json](scan.json) holds the latest scan's inputs to the report.

## The denylist rule
Frozen forward lanes reserve venue funding and price data after their freeze dates. [denylist.csv](denylist.csv)
lists them, one row per (venue, coin set, data kind, start, end, lane). Each row cites the PREREG line of the
lane's venue set and the source of its end date ([pending_power table](../../../docs/reviews/pending_power_20261222/table.csv)).
A coin set is `all`, a `|` list, or `file:<symbols.csv>` (its `key` column and the venue's own column). A missing file
reserves every coin.

`radar.guard(venue, coin, start, end, kind)` raises `Reserved` before any funding, gap, P&L, premium, price or book
statistic on a reserved series. `guard_contract()` also guards a contract that copies another venue's rate: Extended's
RFQ markets pay Binance's or Hyperliquid's current rate as it is, so they count as those reserved series. It runs before each fetch of funding history and before each pair statistic and book
walk. On a reserved venue the radar reads only process facts: listings, delistings, contract specs, funding design,
fees and terms. Whitelisted fields are kept and no funding value is stored. HIP-3 dexes count as Hyperliquid.
Measurement lanes with no decision (R224, R404, R406, R413, R420-R429, R498) reserve nothing.

On 2026-12-22 almost every venue the lab knows is reserved: Binance, Gate, KuCoin, MEXC, Kraken, Hyperliquid
(all dexes), Lighter, OKX EEA X-Perps and spot, GMX and Jupiter. Deribit is reserved until 2026-12-23 (R523), then
only on R520's 89 coins. Aster is reserved on R512's 132 coins and Bitfinex on R524's 69. **So the live gap scan
covers only non-reserved venues and new venues and listings. That is its purpose.** When a reservation ends, its
venue enters the scan by itself. When a new lane freezes, add its rows to denylist.csv before the next run.

## How to read a report
- The French summary comes first. Then gems are ranked France-open first, then by mechanism, then by net:
  - **design gap:** the long contract has no interest term and the short contract has one (Kraken's mechanism), or
    one at least 1.5 bp/day lower (Extended RWA, Paradex TradFi);
  - **clamp gap:** both carry the 0.01%/8h interest, but the long contract pulls toward it only within a narrower band
    (Orderly cap_ir +-0.01% against +-0.05%), so a negative premium passes through on the long side;
  - **inverse design:** the floorless contract is the short leg;
  - **level gap:** both legs share a design, so the gap is about who trades where.
- All figures are bp/day **per unit notional of one leg**. A 1x book posts both legs, so the return on capital is
  half. `fwd` multiplies the net by 0.18, the measured carry shrinkage, as a rough forward guide.
- **next:**
  - *propose a frozen forward lane*: a design gap open to French residents on both legs;
  - *check terms*: a pass on a venue the owner cannot use, or with unverified access;
  - *watch*: everything else.

  None of these moves money: AGENTS.md rules 5 and 6 still apply.
- A trailing 14-day gap is not an expected return. Squeezed small caps dominate the passes, and their gaps end
  abruptly, with price risk on two venues. The first run is a baseline, so the 'new since last state' flags start
  with the second run.

## Runs
- [2026-12-22.md](2026-12-22.md): first run (RADAR unit).
- [2026-12-22b.md](2026-12-22b.md): the six new perp DEXs, their due diligence, and the Orderly clamp-gap proposal
  ([history_orderly_extended.json](history_orderly_extended.json)).

## Limits (not checked)
- Venue access from France is the lab's note (`lab/allvenue.py`, venues.csv), not legal advice.
- Bitget publishes no interest term in its API. The `lab/funding_math.py` default (0.01%/8h) is assumed when the
  scan labels a mechanism.
- Probe URLs for new venues are best guesses at public endpoints. A failed probe does not prove that no API exists.
- Venues that refuse GitHub's US runners show under `errors` in the report.
