# FINDINGS: hft_ofi_v1 (R534). Order-flow imbalance predicts the next second, but by 10-40 times less than a taker pays: BELOW_TAKER_COST

**Verdict: BELOW_TAKER_COST** by the frozen rule. Run once on 2026-11-30, after the PREREG (sha 4f77211f…) was frozen
and pushed in commit cafd6f96. Results: `results/report.json`. Data: `data/hft/book`, 7 recorded days
(2026-10-28..11-05), about 333,000 seconds per series. Trials: 1 decided.

## Results (next second's mid return, bp)
| Series | Next-second slope (bp per OFI sd) | HAC t | R² | Same-second slope | Same-second R² | After top OFI decile | After bottom decile |
|---|---|---|---|---|---|---|---|
| Binance BTCUSDT (decided) | +0.073 | 30.3 | 0.008 | +0.381 | 0.230 | **+0.181** | **−0.192** |
| Binance ETHUSDT (decided) | +0.091 | 37.0 | 0.005 | +0.525 | 0.179 | **+0.212** | **−0.236** |
| Binance BTCUSDC | +0.049 | 19.5 | 0.004 | +0.318 | 0.150 | +0.127 | −0.141 |
| Binance ETHUSDC | +0.056 | 17.0 | 0.002 | +0.435 | 0.119 | +0.140 | −0.154 |
| Bybit BTCUSDT | +0.073 | 34.5 | 0.008 | +0.373 | 0.205 | +0.166 | −0.177 |
| Bybit ETHUSDT | +0.079 | 32.9 | 0.004 | +0.516 | 0.163 | +0.174 | −0.188 |
| Hyperliquid BTC | +0.145 | 60.8 | 0.038 | +0.261 | 0.124 | +0.333 | −0.346 |
| Hyperliquid ETH | +0.190 | 56.7 | 0.026 | +0.378 | 0.105 | +0.435 | −0.470 |

## What it means
- **The relation is real and useless to a taker.**
  - OFI predicts the next second's direction with t from 17 to 61.
  - After the strongest tenth of seconds, the next second moves about 0.2 bp on Binance and 0.4 bp on Hyperliquid.
  - A taker pays about 5 bp a side (assumed), so the move is 10-40 times too small.
  - The same-second relation is the strong one (R² 0.10-0.23), as Cont, Kukanov and Stoikov describe.
- **Hyperliquid follows more slowly.** Its next-second R² (0.026-0.038) is 3-10 times Binance's. Its book takes
  longer to absorb its own order flow. Even there, the next second's move (0.3-0.5 bp) is below Hyperliquid's maker
  fee (1.5 bp, assumed).
- **For the HFT plan on BTC and ETH at one second: closed for a retail account,** taker or maker, at these fees. What
  would reopen it:
  - a fee level near zero (a zero-fee venue such as Lighter, whose tape is recorded in `data/lighter_trades`);
  - a cross-venue lead larger than one venue's own (Binance OFI against Hyperliquid's next second); not measured here.
- **Registry:** M081 and M084 said the data was not held. It is held, and this round answers their feasibility
  question.
- **Forecast:** P(ABOVE_TAKER_COST) 0.02 (F053); resolved 0 in F054.

## What could invalidate this
- **One week of late October 2026.**
- **The 5 bp taker fee is assumed.** A VIP fee tier would not close a 10-40× gap.
- **Quiet seconds carry the mid forward.** That lowers per-second moves on average, but not after top-decile OFI
  seconds, which are active by construction.

## Correction, 2026-11-30 night (room critic of self-review 5, `docs/reviews/room_20261130/critic_self_review5.md`; checked by me)
- **"Closed for a retail account, taker or maker" overclaimed.** This round measured a taker's question: the
  next-second move after the top and bottom OFI deciles, against a 5 bp taker fee. A maker earns the spread and any
  rebate, and pays adverse selection; none of that was measured here. The maker half rested on Hyperliquid's maker fee
  (1.5 bp, assumed) set against the same next-second move, which is not a maker's P&L.
- **Rewritten:** leaning closed for a retail **taker** at one second on BTC and ETH, from 7 days (2026-10-28..11-05).
  A maker design stays open; it needs fills, queue position and adverse selection measured (`lab/maker.py`).
- **The numbers quoted elsewhere:** the decided Binance rows give +0.181 and +0.212 bp after the top decile. The range
  "0.13-0.47 bp" in my commit message and owner notes mixed all eight series and a bottom-decile Hyperliquid value;
  across all series the top decile spans +0.127 to +0.435 bp.
