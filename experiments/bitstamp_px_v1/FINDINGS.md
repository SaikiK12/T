# FINDINGS: bitstamp_px_v1 (R550). The Bitstamp-vs-Hyperliquid funding gap survives its price legs: PARTIAL, but only about the bill on capital

**Verdict: PARTIAL by the frozen rule.** It misses exactly one of the four DATA_PASS tests. The decision numbers
(2x cost, funding + price, 361 days, 13 coins, 2025-12-05 .. 2026-11-30):

| Test | Value | Bar | Result |
|---|---:|---:|---|
| 2x net, annualised on one-leg notional | **+8.64%** | > 0 | pass |
| Newey-West t (lag 20) | **4.58** | >= 2 | pass |
| Halves (first / second) | +9.28% / +8.00% | both > 0 | pass |
| Top-10-day share of the 2x net | **0.521** | < 0.5 | **fail** |

- **Registry:** R550, 1 trial. Registered `REGISTERED/PENDING` **before** the measurement (audit L-07). PREREG sha256
  `3da52e8f…`; the runner verified all 72 pinned inputs before and after the read and wrote nothing until the second
  check passed.
- **Cost sensitivity (decision basis, one-leg notional):** 1x **+10.24%**, 2x **+8.64%**, 3x **+7.04%** a year; NW t
  5.61 / 4.58 / 3.59.
- **Block-bootstrap 90% interval for the 2x net** (30-day blocks, 2,000 draws, seed 550): **+6.2% to +12.7%**.
- It is a mechanism screen on daily bars with equal-notional legs rebalanced daily at no cost. It is **not** a
  trading result and not a return on capital.

## What the number is worth in money (read this first)

| Basis (2x cost) | Annual | Minus the 4.13% bill |
|---|---:|---:|
| One-leg notional (decision basis) | +8.64% | +4.51% |
| **Two-leg capital, 1x margin on each leg** | **+4.32%** | **+0.19%** |
| Stake at 2x leverage on each leg | +8.64% | +4.51% (before any margin-call buffer) |

Each leg needs its own margin on its own venue, so at 1x the money earns **about the bill** (+0.19 points). The
screen's real value is that it is a stable, low-volatility payer that can take leverage, not that it beats cash
unlevered. At 2x leverage per leg, the cash needed halves, but a one-venue squeeze or a venue failure then bites
(see "What it does not test"). After the owner's 31.4% flat tax on gains the 2x-leverage view is about +5.9%, and the
unlevered view is below euro cash.

## What the pre-registered key diagnostic says

R525 found price legs give the funding gap back on liquid pairs (price-gap convergence slope -1.06 to -1.25). That did
not happen here.

| Diagnostic | Value |
|---|---:|
| Funding gross (annualised, one-leg notional) | +10.88% |
| **Price gross** | **+0.97%** (NW t **0.72**: statistically zero) |
| Cost drag at 1x / 2x / 3x | 1.60 / 3.21 / 4.81 points |
| Correlation, price-gap return vs same-day funding gap G | **-0.009** (n 3,772) |
| Correlation, price-gap return vs the trailing signal | **+0.008** (n 3,762) |
| Price-to-funding ratio on position days | **+0.094** (about -1 would mean the price legs give the gap back) |

The two gaps are statistically unrelated. A funding-only run (R549's engine, reproduced here to 1e-12) earns
+8.35% at 2x; adding price legs moves it to +8.64%.

## Where it comes from

- **Both directions earn.** Position days were 54% long-Bitstamp / short-Hyperliquid and 19% the reverse (R549's
  post hoc), so the rule harvests dispersion between the two venues, not only Hyperliquid's interest-term floor.
- **Concentration is moderate, not extreme.** Top-10 days carry 52% of the 2x net (the failing test), 44% at 1x and
  63% at 3x. Excluding the flagged coin-days lowers it to 35% at 1x.
- **Per coin (2x, one-leg notional; NW t in brackets):** BTC +1.4% (0.7), ETH +7.4% (3.5), SOL +10.5% (2.2),
  XRP +3.9% (2.4), DOGE +6.7% (3.8), SUI +6.1% (2.1), ADA +6.3% (1.9), AVAX +16.5% (1.5), LINK +10.2% (3.1),
  **ENA -1.2% (-0.8)**, HYPE +16.4% (3.7), TAO +23.9% (2.6), ASTER +7.0% (1.8). Twelve of 13 are positive.
  BTC, the deepest book, earns the least. The largest coin results are in the thinnest listings (TAO, HYPE, AVAX).
- **Weekday split (2x):** Tuesday +14.1% and Thursday +13.2% against Monday -0.7% and Friday +0.6%. The funding gross
  is flat across weekdays (about 11%); the difference is price noise. Treat it as noise, not a rule.

## The conservative rule that changed the answer

Bitstamp ENA printed 4 daily bars in the window against 360 on Hyperliquid, and its funding was zero on every print.
The draft's first rule gave a missing price a zero price leg while still collecting the funding gap, which would have
credited ENA with a free carry. I found this from a volume-only check before freezing and changed the primary rule:
**a coin-day with any missing price earns nothing** (position and costs unchanged). The old behaviour is the reported
variant `keep_funding_on_missing_price`: 1x +10.92%, 2x +9.32%, 3x +7.71%, top-10 share 0.483 at 2x, which **would have
passed DATA_PASS**. So the conservative rule alone moved the verdict from DATA_PASS to PARTIAL, and it did so only
through the concentration test. Be cautious in either direction: the result is on the line, not clearly on one side.

- 549 missing-price coin-days in the overlap (306 with a position), mostly ENA (235 position days), ADA/AVAX/LINK
  (20-28 each). They account for 5.9% of the funding gross.
- 14 coin-days (0.37%) were flagged by the 2% mark-mismatch guard; 6 had a position. Removing them leaves the
  conclusion unchanged: 1x +8.89%, NW t 5.73, top-10 share 0.35.
- Bitstamp daily notional: median 1.26M USD, 10th percentile 109k USD, 4.5% of coin-days under 50k USD.

## What it does not test (every one of these can erase the result)

- **Funding formula and venue.** Bitstamp's funding formula and the unit of `funding_rate` are unverified: the unit is
  consistent with the premium (three live reads, `PREREG.md` of R549), the formula is behind a bot challenge and is
  unread. Whether prints are paid as published is unknown.
- **Access.** Whether a French resident can trade Bitstamp perps directly, or only through Robinhood Europe at 2 bp +
  0/2 bp (not the -0.5/+1.5 bp used for the cost scale), is unverified. The 1x cost used here is 2 bp Bitstamp + 4.5 bp
  Hyperliquid per leg-side; 2x and 3x bracket the Robinhood route.
- **Rebalancing.** Equal notional is restored daily at zero cost and ignores drift; a real book pays that and spreads.
- **Capacity.** One-leg notional per slot was not sized. Slots in thin names (AVAX, LINK, ADA at median 0.3M USD a day)
  will not take size.
- **Venue and margin risk.** No liquidation, margin call, squeeze, auto-deleveraging or venue-failure model. The lab's
  own stake model puts venue failure at about 2% a year of the stake; that alone eats half the +4.5 points above.
- **Daily bars.** Last-trade closes on a thin venue; no executable book walk at the entry hour.
- **Seen and selected.** The window was read once by R549 (funding-only); this lane's data were fetched after R549's
  result. The universe is 13 coins that both venues list now (survivors). A forward lane is the only real test.
- **Newey-West.** The frozen lag-20 t is 4.58. R549's lag-10 t of 7.26 fell to 4.26 at lag 60, so the persistence of
  positions makes any t overstate. The bootstrap interval is the better summary.

## What this earns

- **A forward paper lane is justified**, under a new id, because a PARTIAL with a positive 2x net, 12 of 13 coins
  positive, uncorrelated price legs and a bootstrap interval entirely above zero is the lab's usual bar for one
  (`PREREG.md` "what a verdict earns"). It must record Bitstamp books and funding at each decision, use the
  Bitstamp recorder cadence proposed in `docs/reviews/room_20261204/bitstamp_verify.md`, and test the Robinhood-route
  fee, not the Bitstamp-direct one.
- **It earns no money.** The first thing to settle is access (can the owner open the account) and the funding formula,
  both of which need the owner or a rendered browser. Nothing here authorises an order.
- **The honest size of the prize:** about **+4% on capital at 1x, about +8% at 2x per leg**, before venue risk, tax and
  rebalancing cost. That is a sleeve like the Kraken book (about 40-50 EUR a year at stake 1), not a breakthrough.

## Forecast

| Forecast | Event | P | Outcome |
|---|---|---:|---:|
| F119 | R550 reads DATA_PASS | 0.14 | 0 (PARTIAL; top-10 share 0.521 against 0.5) |

## Reproduce

`python scripts/run_bitstamp_px.py` (verifies the frozen PREREG and all 72 pinned inputs first; refuses to run
twice). Data: `python scripts/fetch_bitstamp_hl_prices.py` and `python scripts/fetch_hl_funding_bitstamp.py`.
