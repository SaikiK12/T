# FINDINGS: gap_breadth_ext_v1 (R535). In the seven weeks after R525's window, the twelve design-gap books earned about nothing at 1x and lost at 2x: WEAK, carried by the seen pairs

**Verdict: WEAK** by the frozen rule (`PREREG.md`, "Decided"): portfolio mean > 0 but NW t < 1. Under the reading rule
written before the run (`DEVIATIONS.md` item 2), the decided row and the ten-pair row differ in sign, so the result is
**"carried by the seen pairs"**. Run once on 2026-12-01; `results/report.json` was written at 07:40 UTC:
- Binance's November funding archive appeared between 07:32 UTC (HTTP 404) and 07:38 (the fetch).
- `scripts/fetch_gap_ext.py fetch --venues binance` (manifest sha aef545ab) ran after the PREREG (sha 8ad898c0) and
  after the Bitfinex fetch (2026-11-30 22:33 UTC) and the Gate fetch (2026-12-01 03:27-03:31 UTC, manifest times).
- All 15 hashed inputs matched their PREREG digests before the run.

## Numbers (`results/report.json`; `results/post_checks.json` from `scripts/check_gap_ext_post.py`)
| Quantity | Value |
|---|---|
| Reproduction against R525 up to 2026-09-29, 12 pairs | max gap 1.0e-16 on every pair (frozen bar 1e-12); day sets and NaN counts match (`day_sets_match: true`) |
| **Decided: equal-weight portfolio, 2026-10-01..11-16, 47 days, 12 pairs live every day** | **+0.82%/yr at 1x; NW t 0.25 (iid t 0.10); 53% of days positive** |
| NW standard error and 95% interval of that mean (lag 10) | 3.3 points a year; −5.7% to +7.4% a year |
| The same at 2x / 3x costs | −0.53% / −1.88% a year |
| With the forced-exit day (48 days) | −0.50%/yr, NW t −0.16 |
| By month (annualized) | October +1.29%; November 1-16 −0.07% |
| **Ten-pair row (without kraken+hyperliquid and deribit+hyperliquid, the seen pairs)** | **−0.46%/yr, NW t −0.12 (iid t −0.05): FADED if it had been decided** |
| The 12 months before (2025-10-01..2026-09-29), same run | +7.47%/yr, NW t 5.26 (iid t 4.34) |
| The same year on its 303 days with all 12 pairs live (like for like) | +9.33%/yr |
| The same year, ten-pair row | +6.86%/yr |
| Sleeve: Kraken (4 pairs) | +10.9%/yr, NW t 2.88 (iid t 2.04) |
| Sleeve: Deribit (4 pairs) | +5.05%/yr, NW t 2.70 (iid t 1.13) |
| Sleeve: Bitfinex (4 pairs) | **−13.5%/yr, NW t −1.73 (iid t −0.71)** |

Every pair's daily net has a lag-1 autocorrelation between −0.31 and −0.64 in this window, so its NW t is about
1.5-3 times its iid t. Both are given; neither is decided on.

| Pair | 1x %/yr | NW t | iid t | 2x | 3x |
|---|---|---|---|---|---|
| kraken+binance | +11.4 | 2.95 | 1.87 | +9.1 | +6.8 |
| kraken+gate | +14.8 | 2.13 | 1.82 | +13.4 | +12.0 |
| kraken+hyperliquid (seen: R508) | +7.5 | 2.44 | 1.20 | +5.5 | +3.5 |
| kraken+kucoin | +10.1 | 2.21 | 1.59 | +8.4 | +6.8 |
| bitfinex+binance | −15.4 | −1.64 | −0.75 | −16.2 | −17.0 |
| bitfinex+gate | −17.6 | −2.10 | −0.88 | −18.1 | −18.6 |
| bitfinex+hyperliquid | −8.6 | −1.38 | −0.50 | −9.0 | −9.3 |
| bitfinex+kucoin | −12.4 | −1.55 | −0.62 | −12.8 | −13.1 |
| deribit+binance | +4.7 | 2.80 | 1.24 | +2.6 | +0.5 |
| deribit+gate | +4.0 | 1.81 | 0.90 | +2.3 | +0.7 |
| deribit+hyperliquid (seen: R519) | +7.1 | 3.28 | 1.34 | +5.9 | +4.7 |
| deribit+kucoin | +4.4 | 1.88 | 0.77 | +2.5 | +0.6 |

## What it says (my reading; only the verdict line above is decided)
- **The portfolio's level was lower than the year before, but 47 days measure it loosely.**
  - It earned +0.82% a year at 1x, and −0.53% at 2x, the cost the PREREG calls realistic (measured Kraken costs are
    15-20 bp, `PREREG.md:66-67`).
  - The prior year earned +7.47% (+9.33% on its days with all twelve pairs live). This window's 95% interval,
    −5.7% to +7.4%, just excludes +7.47 (z 2.0 against the window's own NW error).
  - Against the level a −30%-a-year decay would predict at this window's centre (about +6.0%), z is 1.55, not
    significant. That decay estimate describes card A1's book, not this portfolio (`docs/strategies/STRATEGY_BOOK.md:59`).
  - So "lower" is likely and "gone" is not shown. Forty-seven days cannot tell a regime from a trend (pre-mortem 3, 5).
- **The ten pairs without the two seen pairs earned −0.46% a year, against +6.86% for the same ten the year before.**
  Six of these ten still carry a leg I had seen: Kraken's funding was read as a leg in R511 and R515, and Deribit's
  legs partly through R519 (`PREREG.md:86-90`). So the ten-pair row is "without the seen pairs", not "unseen".
- **The sleeves differ by venue.**
  - Every Kraken pair and every Deribit pair kept a positive 1x mean, with NW t 1.8-3.3 and iid t 0.8-1.9 each.
  - Every Bitfinex pair lost, from −8.6% to −17.6% a year (iid t −0.5 to −0.9).
  - This rests on three clusters, each sharing one floorless leg, so it is one comparison of three venues, not twelve
    independent pairs.
  - It does not support R533's reading either way. R533's labelings that beat the floor labeling "combine Bitfinex
    with two floored venues" (`docs/LESSONS.md:134-135`), and the Bitfinex sleeve is the one that lost here.
- **The money pair (Kraken + Hyperliquid) earned +7.5% a year at 1x (NW t 2.44, iid t 1.20) and +3.5% at 3x.** That
  window is seen through R508 (`DEVIATIONS.md` item 1), so this row is not new evidence for card A1.

## What follows
- **Frozen in the PREREG (`PREREG.md:50-56`):**
  - **WEAK:** "the cards gain the numbers; no rule changes". Cards A1-A4 in `docs/strategies/STRATEGY_BOOK.md` carry
    this window's rows.
  - **The December rule and dates do not change** (`docs/reviews/december_decision_20261125.md`). FADED would have
    halved the stake I propose after a December pass. The decided verdict is not FADED, so that halving does not
    apply.
- **My reading beside it, deciding nothing:**
  - The ten pairs without the two seen pairs read as faded.
  - The Bitfinex sleeve's fall bears on R524 (Bitfinex + Binance paper) and R527 (three venues combined). Their
    forward windows start on 2026-11-25 (`registry/rounds.csv:304`; R527 reads R524's common days) and do not overlap
    this one.

## Forecasts (`registry/forecasts.csv`)
- F055, P(HOLDS) 0.43: resolved 0.
- F056, P(FADED) 0.22: resolved 0. `DEVIATIONS.md` item 5 corrected this to about 0.25 before the run; F056 is scored
  as written.
- The verdict was WEAK, to which I gave about 0.35 as written (0.32 with the corrected P(FADED)).

## What could invalidate it
1. **47 days.** The power at full strength was about 0.71 for t ≥ 1, at the expected t of 1.56 (`DEVIATIONS.md` item 5).
   A WEAK is "no evidence either way" by the pre-mortem's own words, even though the level and the ten-pair row both
   point down.
2. **Partly seen** (`DEVIATIONS.md` item 1): Kraken's and Deribit's legs, Kraken + Hyperliquid and Deribit +
   Hyperliquid. The ten-pair row removes only the two seen pairs, not the seen legs.
3. **Data copies.** Binance, Gate and Bitfinex come from extended copies under `data/gap_ext_20261117/`.
   - The 1e-16 reproduction covers the held period, up to 2026-09-29, only.
   - The October-November rows were checked only indirectly: before the freeze, a rebuild of September 2026 by the
     same code paths equalled the held rows (`PREREG.md:34-36`). No independent source was compared for October and
     November.
   - Binance's klines were written before the fetch checks for the November funding archive (`DEVIATIONS.md` item 4).
     The fetch ran only once the archive was listed.
   - A November-only fault in one venue's archive would show as that venue's pairs moving together. The Bitfinex pairs
     do move together, so Bitfinex's October-November files are the first thing to check if the Bitfinex sleeve is
     used for any decision. The fetch log was not re-read for this page.
4. **One regime.** October-November 2026 may be a single market episode. The by-month row shows October positive
   and November flat.

## Trials
- 1 (the portfolio verdict). Program trials 9,785,797 after, as the PREREG forecast.

## Corrections after the critic (`docs/reviews/room_20261201/critic_r535_findings.md`)
- Every number in the first draft matched the files; the corrections are all in the prose, and most made the first
  draft's story cleaner than the data.
- **Accepted:**
  - E1: "the unseen ten pairs" became "the ten pairs without the two seen pairs", six of which carry seen legs.
  - E2: only the WEAK line and the December line sit under "frozen"; the rest moved to "my reading".
  - E3: R524's and R527's windows start on 2026-11-25, not 11-19.
  - E4: the reproduction covers the held period only; the October-November copies were checked only indirectly.
  - E5: "a drop of about 90%" replaced by the interval, z 2.0 against the prior year and z 1.55 against the decayed
    level.
  - E6: the iid t is given beside every NW t.
  - E7: the 2x result is in the text and the title.
  - E8: the R533 agreement is withdrawn.
  - E9: the decay line is `STRATEGY_BOOK.md:59`, and it describes A1's book.
  - E10: the power is 0.71.
  - W1: like-for-like prior-year levels added.
  - W2: the sleeve split is three clusters.
  - W3: the title says "at 1x and lost at 2x".
  - W4: fetch times and `DEVIATIONS.md` item 4 added.
  - W5: the residual is 0.32 with the corrected P(FADED).
  - W6: the F058 note now cites the decided twelve-pair mean.
- **One number differs from the critic's:** z against the prior year is 2.0 by my recomputation
  ((7.47 − 0.82) / 3.33), not about 1.8.
