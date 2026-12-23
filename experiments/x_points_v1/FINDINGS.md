# FINDINGS: x_points_v1 (R921), points-season base rate on perp DEXs

**Verdict: NULL** (T1 by the frozen rule: the treatment-C bound straddles 0, the treatment-Z upper bound is below 0).
PREREG `a165625c` frozen at commit a9b5fdb53 before any token price was read. Review:
`docs/reviews/points_base_rate_20261223.md`. Code: `scripts/run_x_points.py`, `scripts/points_fetch.py`, KATs in
`tests/test_x_points.py`. Data: `data/points_20261223` (provenance `docs/provenance/points_20261223.json`).

## Universe (24 programmes, `frame.csv`, `facts.csv`)
Tokenless Derivatives protocols with TVL of at least $10M on DefiLlama's airdrops page, Wayback captures 2024-05-21
and 2025-03-28. Status from the protocols' pages (sha256 in `fetch_log.jsonl`) or, where those were blocked,
secondary pages (flagged):
- TGE with all facts, 11: Hyperliquid, Drift, Zeta, Orderly, Bluefin, SynFutures, KiloEx, MYX, Avantis, Aster, Paradex;
- TGE with missing facts, 4, excluded: Storm Trade, Particle LAMM, Contango V2 (an option airdrop, which the frozen
  measure cannot value), Kinetix;
- NO_TGE by 2026-10-01, 6: Ethereal, Reya, 01, Wasabi, Surf Protocol, Blitz;
- NO_PROGRAMME, 3: FlashTrade (its token went mainly to NFT holders), Helix, Opyn Squeeth.

## Per programme (taker case 1x, cost 10.38 bp per dollar of volume, 9.88 for Hyperliquid; TGE + 30 days)
| Programme | TGE | Tokens to points users | Pre-TGE volume ($bn) | Reward (bp per $ of volume) | Ratio r |
|---|---|---|---|---|---|
| Hyperliquid | 2024-11-29 | 310M HYPE (31%) | 457.1 | 188.8 | 19.11 |
| Aster | 2025-09-17 | 704M ASTER (8.8%) | 126.6 | 60.1 | 5.79 |
| Avantis | 2025-09-09 | 125M AVNT (12.5%) | 20.5 | 50.1 | 4.83 |
| Drift | 2024-05-16 | 120M DRIFT (12%) | 22.0 | 24.1 | 2.32 |
| Bluefin | 2024-12-11 | 131.9M BLUE (13.19%) | 35.3 | 14.7 | 1.41 |
| MYX | 2025-05-06 | 67M MYX (6.7%) | 4.1 | 12.4 | 1.20 |
| Zeta | 2024-06-27 | 70M ZEX (7%) | 10.1 | 3.4 | 0.33 |
| Orderly | 2024-08-26 | 133M ORDER (13.3%) | 77.9 | 2.7 | 0.26 |
| SynFutures | 2024-12-06 | 750M F (7.5%) | 225.5 | 1.8 | 0.17 |
| KiloEx | 2025-03-27 | 100M KILO (10%) | 35.8 | 1.1 | 0.11 |
| Paradex | 2026-03-05 | 250M DIME (25%) | 246.3 | 0.3 | 0.027 |

Source: `results/programmes.csv`, `results/summary.json`.

## Tests
- **T1 (decisive).** Mean ln r, two-sided 95% t bound by programme:
  - C (censored), n 11: -0.22 (sd 1.97, CI -1.55..+1.10, t -0.37), a geometric-mean ratio of 0.80;
  - Z (reward 0 at the cut, the 6 NO_TGE at ln 0.01), n 17: -1.77 (CI -3.14..-0.40, t -2.74), a geometric mean of 0.17.
  - Not PASS (both lower bounds below 0). Not FAIL (C's upper bound is above 0). NULL.
- **Cost multiples (L1).**
  - 2x: C -0.91 (CI -2.24..+0.41), Z -2.22 (-3.45..-0.99).
  - 3x: C -1.31 (-2.62..+0.003), Z -2.47 (-3.62..-1.32).
- **Maker case (L2,** venue 2 bp default + HL maker 1.5 + drag, 4.38 bp**).** C +0.65 (-0.68..+1.98, t 1.09), Z -1.21
  (-2.76..+0.35). The maker case assumes both legs fill passively, which a delta-neutral farm cannot count on.
- **Horizon (L3).** TGE + 0: C -0.27, Z -1.80. TGE + 90: C -0.58, Z -2.00 (Bluefin 0.39 -> 0.07; MYX 0.08 -> 0.33).
- **Both sides earn points (L4,** V doubled**).** C -0.91, Z -2.22.
- **Crowding (L5, M1305).** TGEs in 2024 (n 6) -0.01 against 2025-26 (n 5) -0.47: a difference of +0.45, Welch t 0.35. No
  decline can be detected at these n.
- **Fee level (L6).** Not informative: only Hyperliquid's fee was read; the other 10 venues carry the 5 bp default.
- **What earned points (L7).** Volume-only (n 4) +0.17 against volume plus OI, deposits or LP (n 7) -0.44.
- **Best programme (L8, M1304).** Hyperliquid carries 53.7% of the sum of r.
- **Equal-cost book (L9, M1304).**
  - C: mean r 3.23 (bootstrap lower bound 0.80), median 1.20.
  - Z: mean r 2.09 (lower bound 0.44), median 0.17; without Hyperliquid 1.03.
- **Primary-source-only subset (L10),** n 6: -0.40 (CI -2.08..+1.28).
- **L11** (the brief's candidates outside the frame): not run.

Trials run: 22 (23 planned; L11 not run). Read against `registry.program_trials()`: nothing here is significant
after the program's trial count, and nothing claims to be.

## Checks
- **Second price source** (`check_second_source.json`):
  - HYPE perp daily close on Hyperliquid on 2024-12-29: -1.3% against coins.llama.fi;
  - Binance USD-M daily (open+close)/2 for ASTER (2025-10-17): +11.7%, and for AVNT (2025-10-09): +5.9%;
  - MYX: no Binance file for that day.
  These gaps move ln r by 0.01 to 0.11, small against an sd near 2.
- **CoinGecko's free API** answered 401 (a key is now required).
- **Data rule.** Every price request was a point query before 2026-10-01. Volumes come from the 2026-03-01 capture.

## Biases and what was not checked
- **Generous to H-POINTS:**
  - vesting is ignored;
  - sybil filters are ignored;
  - the whole airdrop is credited to traders where a source gives one figure;
  - the NO_TGE floor is ln 0.01 rather than minus infinity.
- **Against H-POINTS:** the volume window starts at the first DefiLlama volume day. Points began later on Hyperliquid
  (2023-11-01 per its docs, against data from 2023-02-26), and Aster's history includes APX volume from 2023-04-21.
- **Venue fees:** the 5 bp default is used for 10 venues. Paradex's retail zero fee was not read; it would double
  Paradex's r to about 0.05.
- **Secondary-source facts:** 5 of the 11 programmes rest on secondary sources for the share or the TGE day
  (Hyperliquid's 31% is not on its docs page; MYX, Avantis and Paradex pages answered 403 or 404).
- **Survivorship from the frame itself:** Lighter, the most cited recent payer, is outside the frame. DefiLlama listed
  "Lighter V1" as a 0-TVL Dex in both captures.
- The farm's points share is assumed equal to its volume share.
