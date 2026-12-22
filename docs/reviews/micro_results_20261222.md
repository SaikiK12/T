# Track C micro results: R700, R701 and R702 (2026-12-22)

These are the three pre-registered microstructure lanes of the Kiro edge campaign (method dossier
`docs/methods/c_micro_maker.md`, frozen and hashed by all three PREREGs, so it is not edited). Each lane froze its
PREREG, locked its implementation before any statistic, and committed its selection before validation or the
holdout was read. None passes. Program trials: 9,786,486 including R700-R702 (`lab.registry.program_trials`).

| Lane | Question | Data | Verdict | Numbers (bp per fill or trade) |
|---|---|---|---|---|
| [R700 c_maker_lat_v1](../../experiments/c_maker_lat_v1/FINDINGS.md) | Binance USD-M touch quote at latency 0.25-5 s, gated or not, 8 alt perps | Binance archive tick, 2023 discovery, 2024 validation | NULL | 0 of 30 decided cells eligible; all 240 cells lose before fees; best fee-0 −1.94 (t −22.3, 79,632 fills); 1 s markout −1.35 to −1.39 against a 0.2-0.8 half-spread |
| [R701 c_leadlag_v1](../../experiments/c_leadlag_v1/FINDINGS.md) | Binance leads Bybit/OKX: taker or gated passive follower | Binance + Bybit ob500 + OKX trades | BELOW_COST (registry NULL) | Bybit trails, but 0.2-0.5 of the move is left after 1 s against an 11 bp taker cost; the gated maker is adversely selected |
| [R702 c_zerofee_hedge_v1](../../experiments/c_zerofee_hedge_v1/FINDINGS.md) | zero/near-zero maker fee (Lighter 0, MEXC 6 API) touch quote, held or hedged on Binance | own live recording, 4.048 h, 2026-12-21/22 | NULL | 0 of 12 eligible; all 12 lose before fees in both halves; Lighter hedged L 1 s gross −2.75 / −2.41, net 1x −7.75 / −7.41; mid −1.9 (Lighter) / −2.6 (MEXC) past the limit at the fill |

## One mechanism explains all three
- **The maker routes lose at the fill.** A passive order filled only when a trade prints strictly through its limit
  is filled after the market has moved through it.
  - R702 measures this directly. At the fill's own receive time the venue mid is already 1.9 bp (Lighter) and
    2.6 bp (MEXC) past the limit. The quoted half-spread is 1.26 bp on Lighter and 0.86 bp on MEXC.
  - At Binance (R700) the move after 1 s is 1.4 bp against half a tick.
  - The thinner the name, the larger the loss: MEXC hedged gross is −4.7 to −5.3 on the thin names against
    −2.8 to −2.9 on the core ones.
- **A zero fee does not change this.** Lighter's unhedged cells pay nothing and still lose 1.9-3.7 bp per fill.
  Lighter's 300 ms taker delay does not protect a Standard maker either, because its own cancel also waits
  0.25 + 0.3 s.
- **A hedge only adds cost.** On Binance the hedge costs 5 bp (taker, assumed) plus a 0.6-0.8 bp half-spread, while
  Binance moves under 0.35 bp over 1-5 s. The loss is on the venue leg, before the hedge.
- **The taker route loses to its cost.** R701's lead-lag leaves 0.2-0.5 bp by 1 s, against the 11 bp a retail taker
  pays.
- **Book quality is not the cause.** R702's Lighter book was rebuilt from 939,692 updates with 0 nonce-chain breaks
  and 0 crossed states; MEXC had 0 crossed and 0 stale. The Lighter order_book channel lags its ticker by
  50-200 ms. That is pessimistic for the maker and too small to turn −1.9 bp into a gain.

## What this closes
These routes are closed at this machine's receive latency (about 75 ms) and retail fees:
- the strict-trade-through touch maker, on Binance, Lighter and MEXC, hedged or not, at fees of 0 to 6 bp;
- the Binance-to-Bybit/OKX taker follower.

This answers the family ledger's question "Does a zero-fee venue change it (Lighter)"
(`docs/reviews/family_ledger.md:26`) for this fill rule: no. Each sample is short. R702 has 4 hours with 3-4 hour
clusters, so its CR1 t is fragile, but every hour's mean is negative in every cell checked.

## The one next micro step worth doing
None of R700-R702's grids is worth a rerun: more hours, other L or other H cannot fix a loss that is already there
at the fill. **One mechanism has not been tested.** Quote one tick inside the spread on a zero-fee venue (Lighter
Standard), so that the order is alone at its own price level. Then any trade at that price fills it, not only a trade
through it, and the fill no longer requires the market to have passed the quote.
- **Why it might work:** the measured half-spread leaves room on the wide names (Lighter OP 3.4, 1000PEPE 2.6,
  VVV 2.1, ARB 1.9 bp half-spread). R431 measured the average taker's markout at +0.55 bp at 1 s (USDC trades
  outside lead windows, `experiments/rawlead_v1/FINDINGS.md:60`).
- **Why it might fail:** faster makers (Lighter Advanced, 140 ms) can join or step ahead at once. The 0.55 s cancel
  exposure remains. The fill is still conditional on a taker choosing to hit it.
- **Prior about 5%.** It needs a new PREREG with an id from the unit's block and a fresh recording: R702's 4.05 hours
  are spent, discovery and holdout both read.
  `scripts/c_record_live.py` and `scripts/c_live_manifest.py` already do the recording and its coverage count.
- **If one unit is spent on micro, this is the only candidate.** Otherwise micro is closed for the lab's means, and
  the lab's live evidence stays in carry (R510/R527) and the house vaults.
