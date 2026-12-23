# PREREG: x_points_v1, did farming perp-DEX points programmes pay more than a hedged farm cost?

Freeze with `lab.prereg.freeze()` before any reward or ratio statistic. After that this file is never edited.

- **Registry id:** R921
- **Owner (single writer):** Kiro unit POINTS, branch `kiro/w12-points`
- **Date registered (UTC):** 2026-12-23

Method rows: M1244 (CHANGELOG's candidate, updated by this lane), M1303 (points base rate on a point-in-time
tracker frame, T1), M1304 (equal-cost "farm everything" book and the best programme's share, T2), M1305 (crowding:
payoff by TGE cohort, T2). Lane family: `events` (closest existing family: a TGE is a dated token-supply event, as in
the unlock and listing lanes `unlocks_v1`, `listings_v1`; the payer is the token's future holders through dilution).

## Hypothesis
**H-POINTS.** Across completed perp-DEX points programmes, the value delivered to points holders at TGE + 30 days,
per dollar of what a hedged farm would have paid to earn those points, was above 1 on average.

## What was read before this freeze (disclosure)
- Two Wayback captures of `https://defillama.com/airdrops` (DefiLlama's list of protocols without a token):
  20240521000426 (the last HTTP 200 capture at or before 2024-06-30, sha256 `483c0c28...`) and 20250328090335 (the
  last 200 capture at or before 2025-03-31, sha256 `3f1f4621...`). Used for the frame only (name, category, TVL).
- A Wayback capture of `https://api.llama.fi/overview/derivatives` taken 2026-03-01 06:29 UTC (sha256 in
  `fetch_log.jsonl`): protocol names were listed to map the frame; no programme's volume was summed.
- A Wayback capture of `https://api.llama.fi/protocols` taken 2026-09-14 (static metadata: symbol, gecko id).
- Web-search snippets on allocation shares for some programmes. No token price was read by this unit. General
  knowledge disclosure: the author knows that some tokens (for example HYPE) rose after their TGE; the frame rule
  below is set by the captures, not by outcomes.

## Universe (fixed here)
- **Frame:** every protocol in either capture with DefiLlama category `Derivatives` and TVL of at least $10M in that
  capture (TVL as the capture states it). Names that are one programme are merged: Blitz = Blitz Perps (parent Edge);
  Astherus Perps = Aster (the 2024-12 merger of Astherus and APX Finance). 24 programmes (`frame.csv`): Ethereal,
  Drift, Hyperliquid, Wasabi, SynFutures V3, 01, Paradex, KiloEx, Surf Protocol, Storm Trade, Particle LAMM, Blitz,
  Bluefin, Zeta, Kinetix Derivatives, Orderly Network, Reya DEX, FlashTrade, Helix Perp, MYX Finance, Opyn Squeeth,
  Avantis, Aster, Contango V2.
- **Programme status, from primary sources** (the protocol's docs, blog, Medium, newsletter, governance post or its
  own press release; each page read live or from Wayback with URL, UTC time and sha256 in `fetch_log.jsonl`):
  - `TGE`: a token was distributed to points/activity users before 2026-10-01;
  - `NO_TGE`: a points or XP programme for trading is documented, and no token reached users before 2026-10-01;
  - `NO_PROGRAMME`: no points/XP/airdrop programme for traders found; excluded and counted;
  - `PRE_TOKEN`: the token existed before the capture that put the protocol in the frame (a stale tokenless listing),
    so no airdrop was pending; excluded and counted.
  A status that rests only on secondary sources (news, aggregators) is flagged `secondary`; label L10 drops them.
- **Programmes without a TGE before 2026-10-01** are reported under two treatments: **C (censored)**, dropped; and
  **Z (reward 0 at the cut)**, kept with reward 0, entering the log pool at log(0.01) (a 99% loss of the farm's cost;
  the true value is minus infinity, so the floor is generous to H-POINTS).
- The brief's candidates outside the frame (Lighter, Vertex, Aevo, ApeX, Jupiter perps, edgeX, Backpack, GRVT) are
  a check, not part of T1 (label L11, run only if their facts are read in the time box).

## Measures
- **Tokens to points users A** = the share of supply the primary source gives to points/activity users of the
  season(s) that end at the TGE, times total supply. Partner, NFT, testnet-only and community-contest buckets are
  excluded when the source states them separately; when it gives only one airdrop figure, that figure is used
  (generous to H-POINTS). Vesting and lockups are ignored: the whole allocation is valued at the horizon price
  (generous to H-POINTS).
- **Price:** coins.llama.fi `prices/historical/{ts}/coingecko:{id}?searchWidth=12h` at ts = TGE day 12:00 UTC + k days,
  k = 30 (decisive), 0 and 90 (labels). Requests are made only for ts before 2026-10-01; a horizon at or after the
  cut is censored. A sample of at least 3 programmes is checked against a second price source.
- **Reward per dollar of volume** = A x P(TGE + 30) / V.
- **Volume V:** the programme's DefiLlama perp volume (single-counted, as DefiLlama reports it) summed over
  [first day with volume > 0, TGE day), from the 2026-03-01 overview capture (no row at or after 2026-03-01 exists in
  it, so no row at or after 2026-10-01 is read). The window counts all pre-TGE activity (retroactive airdrops reward
  it; the bias is against H-POINTS where points started later). A programme whose TGE is after 2026-02-28 uses the
  capture's rows up to 2026-02-28 (bias for H-POINTS); if the capture has no volume for it, it is excluded and
  counted.
- **Cost per dollar of venue volume (fixed before any reward):** c = venue fee + hedge fee + drag, in bp.
  - Venue fee: the venue's base-tier fee from its own docs for the farm's side (taker case decisive; maker case
    label); when its docs are not read in the time box, a default of 5.0 bp taker / 2.0 bp maker, flagged.
  - Hedge fee: the opposite leg on Hyperliquid at tier 0, 4.5 bp taker (maker case 1.5 bp). For Hyperliquid's own
    programme the hedge is the same 4.5 bp on another venue.
  - Drag: each turn opens and closes notional N (venue volume 2N per turn, 1 turn per day); both legs post N/3 margin
    (3x) costed at the T-bill 1.13 bp/day, and the pair pays an adverse funding spread of 1 bp/day on N:
    (2/3 x 1.13 + 1.0) / 2 = 0.88 bp per dollar of venue volume.
  - Default taker case: 5.0 + 4.5 + 0.88 = 10.38 bp per dollar of volume. Costs are reported at 1x, 2x and 3x.
- **Ratio** r = (reward per dollar) / (cost per dollar); log ratio ln(max(r, 0.01)).

## Tests
- **T1 (decisive, M1303).** Pooled mean of ln r across programmes (taker case, 1x, TGE + 30), two-sided 95% Student-t
  bound by programme. Treatment C: programmes with status TGE and all facts. Treatment Z: C plus NO_TGE programmes at
  ln(0.01). **PASS** if the lower bound is above 0 under both C and Z. **FAIL** if the upper bound is below 0 under
  both. **NULL** otherwise.
- **T2, labels (not decisive):**
  - L1 cost 2x and 3x (C and Z); L2 maker case (C and Z); L3 horizon TGE + 0 and TGE + 90 (C and Z); L4 both-sides
    volume, V doubled because maker and taker both earn points (C and Z);
  - L5 crowding (M1305): mean ln r of TGEs in 2024 minus TGEs in 2025-2026 (C), Welch t;
  - L6 fee level: venues with a base taker fee at or below 2.5 bp against the rest (C);
  - L7 what earned points: volume-only programmes against programmes that also scored open interest, deposits or LP
    (C), from the primary source;
  - L8 the best programme's share of the sum of r (C and Z) (M1304);
  - L9 the equal-cost book (M1304): arithmetic mean of r with a percentile-bootstrap 95% lower bound by programme
    (seed 921, 20,000 draws) (C and Z);
  - L10 primary-source-only subset (C); L11 brief candidates added (C), if read.
- **T3, owner fit (static, no statistic).** For programmes live on 2026-12-23 (C44's tracker, read live and hashed):
  whether a French resident may use them (the venue's terms), the French tax treatment of airdrops (official
  sources), and the capital a hedged farm locks per $1M of monthly volume at 3x.

## Power (`scripts/run_x_points.py power`, `power.json`; counts only)
MDE80 of the mean ln r (one-sided 2.5%, power 80%, Student t): at n = 24, 0.60 / 0.90 / 1.20 / 1.79 log units for
sd 1.0 / 1.5 / 2.0 / 3.0; at n = 16, 0.75 / 1.12 / 1.50 / 2.25; at n = 12, 0.89 / 1.33 / 1.78 / 2.66. Airdrop values
spread over orders of magnitude, so sd near 2 is likely: the lane detects an average ratio of about e^1.2 to e^1.5
(3.3x to 4.5x cost) and reads a smaller true edge as NULL. Treatment Z adds programmes at ln(0.01) = -4.61, which
raises the sd; Z can PASS only if the paying programmes pay very large multiples.

## Trials
23 planned: T1 2 (C, Z); L1 4; L2 2; L3 4; L4 2; L5 1; L6 1; L7 1; L8 2; L9 2; L10 1; L11 1. T3 adds none. The
registry row carries the number actually run. Read against `registry.program_trials()`.

## Forecasts (written at this freeze, before any reward or ratio statistic)
- F904: T1 is PASS (lower bound above 0 under both C and Z), p 0.10.
- F905: the treatment-C point estimate of the mean ln r is above 0, p 0.35.
- F906: under Z, the best programme carries more than half of the sum of r, p 0.65.
- F907: under Z, the equal-cost book's arithmetic mean r is above 1, p 0.55.

## Data rule
No venue funding, price, book or trade row at or after 2026-10-01 is read: price requests are point queries at
timestamps before the cut; volumes come from a capture taken 2026-03-01; static facts (docs, blogs, terms, tax pages)
are read live with URL, UTC time and sha256. No orders, keys or money.
