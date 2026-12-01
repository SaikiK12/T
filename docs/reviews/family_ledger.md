# Family ledger: an answer for every plan (plan step 6), 2026-11-30

> **Correction, 2026-12-01.** The pass shares below came from `scripts/base_rates.py` before its reader was fixed
> (L075). Corrected decided shares: carry 16 of 29 (55%), settle 43%, carry_tradfi 29%, calendar 15%, xsec 14%,
> events 8%, flow 7%, infra 67%; charts 0 of 20, options 0 of 14, micro, portfolio and vaults 0%; all 19%
> (`reflection_20261201_quants.md` §4). The rest of the table is unchanged.

- **Why.** The owner, 2026-11-30: "on essaye de trouver des réponses sur n'importe quel de nos plans micro hft etc."
- **Sources:**
  - pass shares from `scripts/base_rates.py` (run this hour);
  - open methods and held data from the coverage audit of 2026-11-30 (Explore agent; facts checked where cited);
  - today's rounds R532, R533 and R534.
- **One line per family:** what is answered, the one decisive open question, whether held data answers it, and the
  next step.

| Family | Decided (pass share) | What is answered | The decisive open question | Held data? | Next step |
|---|---|---|---|---|---|
| **carry** | 30 (60%) | Cross-venue funding carry pays in sample on 21 pairs (R525, R533). The floor's role is unproven (R533). Kraken pairs clear real costs by far; KuCoin's only at about $1k; Bitfinex+Binance is below cash (`recost_20261130.md`). Month by month the return follows realized cross-venue dispersion in either sign (`reflection_20261125_decay.md` §4) | Does the forward money read confirm Kraken + Hyperliquid (R510 ~12-19, R523 ~12-13)? | forward lanes running | wait for the reads (no peek); Q2: extend R525 to 11-18 |
| **settle** | 7 (43%) | Funding-payment hops pay per trade on the Lighter route (R363); the 1-hour version fails (R387). The 08:00 UTC option venues agree within 1 bp (sweep 11-30) | Do R355 and R364's forward hops pay at live books? | forward lanes running | wait for their reads |
| **carry_tradfi** | 7 (29%) | HIP-3 stock-perp funding carry passed once (R475, t 2.03), below the t > 3 bar (`haircut_20261130.md`) | Does R479's forward confirm? | forward (R479; reads in 2027) | wait |
| **calendar** | 14 (21%) | The weekend fade on 24/7 stock perps holds in sample (R462, R465, R468). Deep-market clocks fail (R528 ES, R532 BTC close) | Does the balanced fade (R530) survive forward, and is the mint gate its cause (W1)? | R530 from 12-04; W1 needs token prices | W1: find a token price source |
| **xsec** | 22 (23%) | Cross-sectional sorts mostly fail after costs | Do OHLC liquidity proxies split residual momentum by tier (M178, M017)? | yes (`data/klines_1h`); the estimators now exist (`lab/formulas.py`) | register one round with Corwin-Schultz tiers |
| **flow** | 12 (17%) | Flow slices pass rarely, and taker costs kill most | Does signed aggressor flow forecast 15-minute returns (C11)? | 7 days in `data/hft/trades`: a feasibility sample only | descriptive only until a longer tape |
| **events** | 14 (14%) | The unlock short paid +3.24% an event once (R265); listings and earnings fail | Does R266's forward unlock short confirm? | forward running | wait |
| **options** | 11 (0%) | The variance premium is real (R411) but does not survive the hedge at taker costs (R409, R410). The weekend option rent closed in 2026 (O3b) | Is BTC's Sunday one-day straddle still rich out of sample (O7d)? | forward only | O7d's monthly tripwire |
| **micro** | 7 (0%) | **HFT at one second on BTC/ETH: leaning closed for a retail taker** (R534, 7 days: the next-second move after the top OFI decile is 0.18-0.21 bp on the decided Binance series, against a 5 bp taker fee; a maker design was not measured). Lighter quote lags and levels fail | Does a zero-fee venue change it (Lighter), or a cross-venue lead (Binance OFI into Hyperliquid)? | `data/lighter_trades`; `data/hft` | one feasibility read of the cross-venue lead, if a cycle is free |
| **charts** | 15 (0%) | Price patterns fail after costs (rounds R243-R249 and others) | none worth a cycle (L031) | yes | closed unless a payer appears |
| **portfolio** | 8 (0%) | Rule-switching and sleeve selection fail | Does an equal-risk sleeve of the forward lanes beat its parts (M281, R285)? | forward journals | wait for R285 |
| **vaults** | 2 (0%) | Picking vaults by past record fails | Does passive HLP/LLP deposit beat cash net of risk (M505)? | branch data | wait for R446 |
| **infra** | 4 (75%) | Costs, fills and accounting are measured where needed | Measured book costs for the five venues without a cost table (Binance, Gate, Hyperliquid, Bitfinex and Deribit alt books) | snapshots only | a cost snapshot lane |

## What this says
- **Three plans give the owner money questions now:** carry (December), the weekend fade (R530 from 12-04) and
  settlement hops. All are forward lanes waiting on their dates.
- **Two plans are closed or leaning closed for a retail account by measurement, not by opinion:**
  - **micro/HFT at one second, for a taker** (R534, 7 days; a maker design is open);
  - **charts.**
- **Two plans have a question the held data answers in one cycle:**
  - **xsec** (liquidity tiers with the new spread estimators);
  - **micro** (the cross-venue lead).
