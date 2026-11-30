# PREREG: hft_ofi_v1 (R534). Does order-flow imbalance predict the next second by more than a taker pays?

Freeze with `lab.prereg.freeze()` before `scripts/run_hft_ofi.py run`. Never edited afterwards.

- **Registry id:** R534. **Method:** M567.
- **Family:** micro (feasibility; no money rides on it).
- **Owner (single writer):** the Claude session that froze it. `scripts/run_hft_ofi.py` is the only writer of
  `experiments/hft_ofi_v1/results/`.
- **Date registered (UTC):** 2026-11-30.

## Why
- **The owner, 2026-11-30:** "on essaye de trouver des réponses sur n'importe quel de nos plans micro hft". Plan
  `/root/.claude/plans/snug-hugging-kurzweil.md`, step 6.
- **The registry is stale on this.** M081 and M084 say the data is not held, but `data/hft` holds 7 recorded days
  (2026-10-28..11-05) of 100 ms top-of-book for BTC and ETH on Binance (USDT and USDC), Bybit and Hyperliquid
  (Explore audit 2026-11-30).
- **The field** (Cont, Kukanov and Stoikov 2014): the contemporaneous price change is close to linear in OFI. The
  lab's formula is `lab/tape.py:26`. Whether the next second is predictable by more than a taker pays is the
  question that decides the HFT plan for a retail account.

## Design (held data only)
- Per (venue, symbol, day):
  - OFI per update, vectorized and tested equal to `lab.tape.ofi`;
  - summed per second and z-scored;
  - the mid at the last update of each second;
  - the next second's mid return in bp.
- **Decided:** Binance BTCUSDT and ETHUSDT, every second of the 7 days.
  - **ABOVE_TAKER_COST** if, for both, the mean next-second return after the top OFI decile exceeds +5 bp and the
    mean after the bottom decile is below −5 bp. The 5 bp is Binance's taker fee per side, assumed.
  - **Otherwise BELOW_TAKER_COST.**
- **Reported, not decided:**
  - the slope of the next-second return per standard deviation of OFI, its HAC t (lag 5) and R²;
  - the same for the same-second return (the CKS relation);
  - all 8 series.

## Samples counted before the freeze (`run_hft_ofi.py check`, no return statistic)
About 333,000 seconds per series: 8 series (Binance BTCUSDC, BTCUSDT, ETHUSDC, ETHUSDT; Bybit BTCUSDT, ETHUSDT;
Hyperliquid BTC, ETH).

## Forecast (written before the run)
- **Base rate:** micro family 0% of decided (`scripts/base_rates.py`).
- **Expected size:**
  - Binance BTC's spread is about 0.001 bp of price;
  - one second's move on a top-decile OFI second is plausibly 0.1-1 bp, an order of magnitude below a 5 bp taker
    fee;
  - the same-second relation should be strong (R² well above 0.1);
  - the next-second slope should be small and positive (continuation) or slightly negative (bounce).
- **P(ABOVE_TAKER_COST) = 0.02.**
- **Why run it at 2%:** it answers the HFT plan for a retail taker in one hour, on held data, and gives the next-step
  size for a maker design.

## Pre-mortem
1. Seconds with no update carry the mid forward, so quiet seconds give zero returns. Accepted: it is the market as a
   taker sees it.
2. Size units are the recorder's integers. The z-score removes the unit.
3. Seven days is one regime (late October 2026). Accepted: this is a feasibility read.
4. Exchange-clock buckets differ by venue. Each series stands alone.
5. A predictive slope can be real and still unusable. The decile means against the fee decide, not t.

## Input hashes
| path | sha256 |
|---|---|
| `scripts/run_hft_ofi.py` | 48d0081ff540d56388cd0ff2c3b81679c19b0c6b924001880d557e6d6c3c47c0 |
| `tests/test_hft_ofi.py` | 7a37fd4a40c56320a33cfe101067f4788e055236ff0907a78e97ce4ba9a1cd85 |
| `lab/tape.py` | 51f1c98f92ab288f7544e1cf591a96067a69eec27aa28c5cfe93bb3889a0d4d2 |
