# PREREG: gex_autocorr_v1 (R540). Does the dealers' gamma change the autocorrelation of 5-minute BTC and ETH returns, and at what share of the mechanical size?

- **Registry id:** R540
- **Family:** options (`registry/lane_families.csv`).
- **Origin:**
  - The owner's remark of 2026-12-02 (CLAUDE.md rule 16): climb the method's highest rung the data allows.
  - Rung e of `docs/methods/gex.md`: Barbon-Buraschi's design on crypto, at the horizon where their effect is
    strongest (5 minutes). Rung d (R539) is climbed.
- **Code:** `scripts/run_gex_autocorr.py`, which reuses R538's position builder (`scripts/kappa_flow.py`) and flow
  loader (`scripts/run_dealerflow.py`) unchanged. Tests: `tests/test_gex_autocorr.py` (5 OK before the freeze).
- **Run:** `python scripts/run_gex_autocorr.py --run`. It verifies this file and every input hash before reading a
  row.

## What the lab and the field already know
- **The field.** Barbon and Buraschi, "Gamma Fragility" (2021), read by me on the PDF (eq. 5, Table VI, PDF p.20 and
  p.39): the daily autocorrelation of h-minute returns on the previous day's dealer gamma imbalance has slope −1.814
  (t −4.83) at 5 minutes, −1.47 to −1.98 at 10-60 minutes, on 2,700 US stocks and 4 indices, 2010-2020. "A unitary
  standard deviation increase in the gamma imbalance proxy is associated to a decrease in autocorrelation between
  1.5% and 2%." The dealer side is assumed, not observed. No out-of-sample test.
- **Their units.** Gamma imbalance = hedgers' gamma × S / 21-day average daily volume, in percent: the share of a
  day's volume that dealers must trade after a 1% move (eq. 2). Across stocks its median is 0.054 and its standard
  deviation 124.5 (Table I).
- **The lab.**
  - R292 tested the 60-minute version (next-day hourly autocorrelation on GEX / perp ADV): validation t −0.06, with
    the wrong sign in discovery (`registry/rounds.csv`, R292 row). **The 5-minute horizon was never tested.**
  - R538 rejected the linear hourly feedback model at its own size (T1m; `experiments/kappa_amplify_v1/FINDINGS.md`).
  - R349 found that fading 5-minute flow extremes is gross-positive in 17 of 18 rules (`registry/rounds.csv`, R349
    row): 5-minute reversal is common in these perps.
- **What this round adds:** the 5-minute horizon, Barbon's exact design, the square-root impact law (not linear),
  and a size test against the mechanical prediction.

## Mechanism
- Dealers short gamma buy after a rise and sell after a fall to stay hedged. If they re-hedge within minutes, their
  trades push the next 5-minute return in the direction of the last one: the autocorrelation rises.
- **The mechanical size.** A typical h-minute move m forces a hedge of |gib| × m of a day's volume. Its impact is
  Y σ √(|gib| m) by the square-root law (Tóth et al. 2011; Y ≈ 0.9 on Bitcoin, Donier-Bonart 2015, p.8). So the
  hedge adds Y σ √(|gib| / m) of the move: that is the predicted shift of the autocorrelation, mech.
- At 2023's medians (BTC: gib −0.109, σ 1.87%, m about 7 bp), mech is about +0.2. b = 1 means the full mechanical
  size; b = 0 means none.

## Data and variables (per coin and UTC day d; `scripts/run_gex_autocorr.py` docstring)
- **Returns:** Binance USD-M perp 5-minute klines, `data/klines_5m` (2023-01..2026-09, no missing bar;
  `docs/provenance/klines_5m.json`). h = 15 and 30 are built from the 5-minute closes.
- **ac_h(d):** lag-1 sample autocorrelation of h-minute log returns whose bars both open on day d.
- **gib(d):** dealer GEX per 1% at 00:00 UTC of d (R538's builder: positions from Deribit taker flow since 2022-01,
  makers read as dealers, Black-Scholes gamma at the last IV) / mean daily quote volume of the 21 days ending d−1, in
  percent. Known at the start of d.
- **mech_h(d)** = −sign(gib) × 0.9 × σ(d−1) × √(|gib(d)| / m_h(d−1)), with σ(d−1) the 5-minute realized volatility of
  d−1 and m_h(d−1) the mean |h-minute return| of d−1. Known at the start of d.
- **Controls, per coin:** log quote volume of d, log realized volatility of d (the bid-ask bounce makes ac rise with
  volatility), σ(d−1). Barbon controls for the day's volume and the lagged IV.
- **Variant without block trades:** the same with gex1_ex (positions from screen trades only).

## Windows
- **Discovery** 2023-01-01..2023-12-31, read before the freeze (`discovery/discovery.log`).
- **Validation** 2024-01-01..2026-09-30 **decides**. Its 5-minute autocorrelations have never been read by any
  round. R538 read the hourly features of this window for another question (hourly impact).

## Trials (3; gate 0) and decision (frozen)
Pooled regression of ac5 on mech5 with per-coin intercepts and controls, common slope b; Driscoll-Kraay errors
(moments summed per day, Newey-West lag 5).
- **T1 (mechanism, all positions):** CONFIRMED if pooled t ≥ 2.24 and both coins' own slopes > 0; REVERSED if
  pooled t ≤ −2.24; else NULL.
- **T1x (mechanism, positions without block trades):** the same rule on mech built from gex1_ex.
- **T1m (size):** on T1's 95% interval: REJECTED if its upper end < 0.3 (the mechanical model at 30% of its size or
  less is excluded); HOLDS if its lower end > 0.3; else UNDECIDED.
- **Bar.** t 2.24 is Bonferroni of t 2.0 over the two mechanism slopes. T1x was added after discovery because it was
  the stronger in 2023 (below); its bar pays for that.
- **Reported, decide nothing:** h = 15 and 30; Barbon's linear form (ac5 on gib, whose sign should be negative);
  each coin; by year 2024, 2025, 2026; a placebo of 500 within-coin shuffles of gib (mech rebuilt), with the
  observed slope's percentile.
- **No money trial.** At b = 0.04 the shift of ac5 is about 0.008. Times a mean |5-minute return| of about 7 bp,
  that is 0.06 bp of continuation per trade, against at least 1 bp of cost. A mechanism test only, like R538.

## Discovery (2023; `discovery/discovery.log`, the frozen functions)
| Spec | Pooled slope (se, t) | BTC (t) | ETH (t) |
|---|---|---|---|
| h5, all positions | +0.040 (0.021, +1.88) | +0.067 (+1.75) | +0.034 (+1.64) |
| h15 | +0.027 (0.024, +1.11) | +0.018 (+0.35) | +0.029 (+1.21) |
| h30 | +0.037 (0.035, +1.05) | +0.045 (+0.46) | +0.036 (+1.00) |
| h5, gib linear (Barbon's form) | −0.026 (t −1.76) | t −1.78 | t −1.57 |
| h5, without blocks | +0.107 (t +3.26) | t +3.71 | t +1.81 |

- **gib in 2023:** BTC median −0.109% of a day's volume (sd 0.131; dealers short 84% of days); ETH −0.126 (sd
  0.483; 69%). That is near the median of Barbon's Table I (0.054) and about two orders of magnitude inside its
  10th-90th percentile range (−14.6 to +37.5).
- **Placebo (200 shuffles):** the h5 slope is above all of them (5-95%: −0.029, +0.019).
- **Specifications seen before the freeze:** about 50 at the coin level: two scratch reads (median-based m; mech with
  the same day's σ, then with σ(d−1); 4 horizons × 2-3 forms × 2 coins) and this table. Same-day σ in mech was dropped because it
  mixes the bounce with the hedge.
- **The discovery verdict, for the record:** T1 NULL (t 1.88 < 2.24), T1m REJECTED (interval −0.002 to +0.081).

## Size, power and forecast (written before any validation autocorrelation was computed)
- **Supply:** about 1,004 days per coin in validation (365 a year per coin).
- **Power** (validation se from discovery's, scaled by √(365/1,004): T1 about 0.013, T1x about 0.020):
  - T1 at the discovery size (0.040): expected t about 3.1, P(t ≥ 2.24) about 0.8; at half that size, t 1.6,
    P about 0.25.
  - T1x at the discovery size (0.107): t about 5.4, P about 1.0; at half, t 2.7, P about 0.68.
- **Prior.** π = 0.3 that a 5-minute effect exists at a detectable size. For it: Barbon's t −4.8 at 5 minutes, and a
  2023 sign that agrees in both coins with the placebo at its top. Against: the options family has 0 passes in 14,
  crypto's gib is tiny, and the 60-minute version (R292) and the hourly model (R538) failed.
- **Forecasts** (`registry/forecasts.csv`, F077-F080):
  - P(T1 CONFIRMED) = 0.3 × 0.53 + 0.7 × 0.0125 ≈ **0.17**;
  - P(T1x CONFIRMED) = 0.3 × 0.84 + 0.7 × 0.0125 ≈ **0.26**;
  - P(T1m REJECTED) ≈ **0.95** (discovery's upper end is 0.08);
  - P(T1 or T1x REVERSED) ≈ **0.03**.
- Both P(CONFIRMED) are above the family's base rate (0/14). The evidence that lifts them is the 2023 discovery:
  same sign in both coins, above all 200 shuffles, and the field's t −4.8 at this horizon.

## Pre-mortem: "it failed because…"
1. 2023 was the winner's curse: t 1.9 at n 365 shrinks to zero. Its design was fixed by the paper (5 minutes) and
   only the without-blocks variant was added after looking, with a stricter bar.
2. The ETF launch (January 2024) raised BTC's daily volume, so gib and its variation shrink in validation: less
   power. The power above assumes 2023's spread.
3. Positions are wrong (block signs, IV rule, near-expiry gamma) and the noise drives b to zero. The without-blocks
   trial covers part of it.
4. mech mixes gib with σ(d−1)/√m(d−1). A volatility state not caught by the controls could carry the slope. The
   shuffle placebo keeps that part and breaks only gib; its percentile is reported.
5. Dealers re-hedge on Deribit futures, not on Binance (the makers' remark in Alexander-Imeraj). The 5-minute
   effect could live on Deribit's own futures, which the lab does not hold (rung g).

## What a result would mean
- **CONFIRMED** (either trial): dealer hedging is visible in crypto at 5 minutes, at a small share of its mechanical
  size (T1m). The method is alive on the rung where the field found it; rungs f, g and h become the next tests.
- **NULL:** rung e is climbed with no effect on Binance at 5 minutes. Rung g (the hedging venue) stays open.
- **REVERSED:** the screen makers' gamma would mark reversal when "short": the sign seen post hoc in R292 and R538.

## Inputs (sha256)
```inputs
3ad036fc3e455776387203589b6ac2f054a878cf8119fa7111fe558352e84d94 data/klines_5m/BTCUSDT.parquet
38853046dbbccfe01f3da0dd5140ebafc097002355c78b138392d05d18b1b5fb data/klines_5m/ETHUSDT.parquet
de1f1d19827126a456e164707d2e149e6987207dacde8d685ee19a2d04303aec data/klines_1h/BTCUSDT.parquet
655c54b706f64320c940cef2765eed554ebfc4c1a276e382267b78d147b05419 data/klines_1h/ETHUSDT.parquet
a72e284388761175b6fc3cc655c11c0c6897cab47d6f9cd78c3d575856fe3930 data/deribit_trades/BTC/flow/2022-01.parquet
867c43c12f24ba7d74d35e713d275e7719dc38794789478e3ee5c78a9c709e2f data/deribit_trades/BTC/flow/2022-02.parquet
e20b0c8580745a5dbf7d24794b90be694cd5e29ae1294434ca3a8098f5df2d57 data/deribit_trades/BTC/flow/2022-03.parquet
0595cf7e22b07ea7abd5babd7046453bc24dc0fcb65f3039e7ba476571f15ab2 data/deribit_trades/BTC/flow/2022-04.parquet
d42e0f74e89d9cc6c624c439149b3ffd50e4d570f275b0c613d754ed54810f5e data/deribit_trades/BTC/flow/2022-05.parquet
acbf94a17c3effdd54a39ac659de932da77abfb44c43bd641d9fed67a705ec3b data/deribit_trades/BTC/flow/2022-06.parquet
d67ac73d7faea6bb3bc8c058c45826beba7c15e05516bfd4ec4e82283d6e088e data/deribit_trades/BTC/flow/2022-07.parquet
34de8df2b39da1b2d85e03f39564b17625541cce79b7c7f61857063a1255bc4b data/deribit_trades/BTC/flow/2022-08.parquet
a894a72c3d9e2d247eb34243af7bb671e9152fce2cd83f0aacd105e190900a83 data/deribit_trades/BTC/flow/2022-09.parquet
3cefe257e4a5944471880f4b55e9f21b8160f42a2b7ea7781b4b55b949e333d7 data/deribit_trades/BTC/flow/2022-10.parquet
ff2b322633008eea7e36eb41912d1cf50da5103064aa3046b6d7f9a9aa94f6e1 data/deribit_trades/BTC/flow/2022-11.parquet
f3ce8275266be14e34b5ed77ef05e740848abc7d4370950c311c2fd155d7ca11 data/deribit_trades/BTC/flow/2022-12.parquet
4630457197b4f561c892adc401df2cca301a4c4925f668b4ed6e5f5dbf1ab74e data/deribit_trades/BTC/flow/2023-01.parquet
e42c8794bce70fdbdd9e87e968016a95f1cc837193f8fe4de6603bb2ff57abc6 data/deribit_trades/BTC/flow/2023-02.parquet
b4ce6da0ab661162942db9007d1a8ddb7b0f968245103166518882181cc8505d data/deribit_trades/BTC/flow/2023-03.parquet
94cdca34247875ab0db1027c8ed15f5020158fcf8783d45adad3e3cd590820b4 data/deribit_trades/BTC/flow/2023-04.parquet
49b050adbf473f11e9abbbd841bc42f14da1a8fff18e2f9bf47a127ec715c1e1 data/deribit_trades/BTC/flow/2023-05.parquet
dcf8078d882e4aefd7b24294723b20af7a7966298ddab331c88d2af0f55e9e78 data/deribit_trades/BTC/flow/2023-06.parquet
a1d1e2d7d3ebdfdddd3e2de6c9036aea9b05f748697eb8118600918ed343fa25 data/deribit_trades/BTC/flow/2023-07.parquet
286d05e17be132c72616e45f54310236eded97e3fa022d48c1475ee8104614e0 data/deribit_trades/BTC/flow/2023-08.parquet
c2839d67e1b7237c8c90db5a65ec13b0c307057ec5bb217805090bcdf5aeecd3 data/deribit_trades/BTC/flow/2023-09.parquet
f1e52ae1b1478b312e95535e90f21f210b24c9acee27c003a4a8397b858f9ed0 data/deribit_trades/BTC/flow/2023-10.parquet
3ceda385f7c09af408df8b579cb65a72f8ebadac8c3328b35968734c1a103be0 data/deribit_trades/BTC/flow/2023-11.parquet
be04326b1dea4a40bf54ebd35ab2e8a11526f51c9ba008feefd70e47b900b584 data/deribit_trades/BTC/flow/2023-12.parquet
1f6bbde4e9e29b176db4329912a53e230fc7c7c81fb8d70fd68d82dd3f718632 data/deribit_trades/BTC/flow/2024-01.parquet
fd0bdc871b416361cb086204463991d5d09c5258040c0f9e6711184e28c220c3 data/deribit_trades/BTC/flow/2024-02.parquet
ca854de7ee072796c59152e2ce1912d89848f3f3778cc38b59be9f4d033ff800 data/deribit_trades/BTC/flow/2024-03.parquet
fb0763ea1780e280be2d24c570260f1aea8109675b2f5e336c136497fe375bef data/deribit_trades/BTC/flow/2024-04.parquet
88a69dd407042b407498b5646105147bb21d3d77533e87987b3ef02f9f920ed7 data/deribit_trades/BTC/flow/2024-05.parquet
7e50eba854f1b31c28541d77e389947a607ef0b17b0052296fa08ab36a85315e data/deribit_trades/BTC/flow/2024-06.parquet
a17e355be940f04c730c18d886f9c586559e28000ea7c95148e92dceeb61362a data/deribit_trades/BTC/flow/2024-07.parquet
bf62037e374f4fbb70cc5ea9d788f32c9817a3adb2b3545db3e42c30d3a2ee81 data/deribit_trades/BTC/flow/2024-08.parquet
4abbc9bc931ec77c90f58d312330b8deb5e7ff69bc465dc5deede7ac911ee01d data/deribit_trades/BTC/flow/2024-09.parquet
39f7ac48c152676201e9f7bde96344a3cb10279b59c38376bd7d821c860ebc39 data/deribit_trades/BTC/flow/2024-10.parquet
95854a1a56fabc2a064ca9db7d0bda1afbdb5a58864a24d54c83ac2029fde92d data/deribit_trades/BTC/flow/2024-11.parquet
044cf54c3f9f04bae0eb9a134c3a997b3fd4e7d601bfc9de92f1416351b166de data/deribit_trades/BTC/flow/2024-12.parquet
6f899888bd436e443acb6a5f8b784b815dcb0f15f3273aac802cfb8f7c387242 data/deribit_trades/BTC/flow/2025-01.parquet
372bd6399b7afb66fb828deda2128665120b6ba38caeb46e8346ed69f2f4e674 data/deribit_trades/BTC/flow/2025-02.parquet
c1d1b946217d8c76b2093bb79ba6926983f9fc4d1b65a3a90b30dca2ca5d1e4b data/deribit_trades/BTC/flow/2025-03.parquet
9df676ae550ae7138629f0a9cd4ff2603a615411f3875b448ed8aaac0e1c7799 data/deribit_trades/BTC/flow/2025-04.parquet
41eefb788a51277546b74c814c708e42766795347caaa5f7ed2c7102cdb59d01 data/deribit_trades/BTC/flow/2025-05.parquet
059894ded8e5f081d1161992035ad01ab4523987d8af29b347914829ef4e1605 data/deribit_trades/BTC/flow/2025-06.parquet
05341ab31d1242a44116a747edeebdc1dce6fd2403cd2c5371fc6d1ede6985dd data/deribit_trades/BTC/flow/2025-07.parquet
62201a9ffc3b78ad7850a585ddcf612924e10f258174b5c54a2efb659583d156 data/deribit_trades/BTC/flow/2025-08.parquet
460522a4602ae0a64e9e1ec2e1360c34c2b3bcb91bbd5f397fd6bab2b2652da2 data/deribit_trades/BTC/flow/2025-09.parquet
cba68a5526ac0fa01e3296e7891f04a8e154a85bc52797cfacf27296ffc23ca3 data/deribit_trades/BTC/flow/2025-10.parquet
0ead245ad7df9c5b57ae86835eb7fc0b03f2783d717d85209a13c5d6c634bcd8 data/deribit_trades/BTC/flow/2025-11.parquet
b23da2e67e6363e2fee4c6fced9b8628a11a1b4f09acb9abe9e9bbca4ffc0275 data/deribit_trades/BTC/flow/2025-12.parquet
507d32a39c23b035859a38c6cb21537d78e80e3d5e0037581bb03a0443ea99f7 data/deribit_trades/BTC/flow/2026-01.parquet
4436a1c2c18de8940ee79546af3eae425915a2e802cea1d0d27e142a8badf89e data/deribit_trades/BTC/flow/2026-02.parquet
97692145016a0d0d5a029255c451ffbb0d600657711dc4c06e8b31c0a5414f92 data/deribit_trades/BTC/flow/2026-03.parquet
3c928e854f8ea76b3f249eca78a3487e6774fcca518afdb322582d2d4df66ef1 data/deribit_trades/BTC/flow/2026-04.parquet
f52866977fe52fa1435facf5e8b398545f5dc8eb8b420800b8aac609db177e12 data/deribit_trades/BTC/flow/2026-05.parquet
cdc337f53904392d8a73c5a9399ee5c3633b3a4251aa156c1a118ef97d6b41d5 data/deribit_trades/BTC/flow/2026-06.parquet
a2616765731d107fdcc6bae1dde9b823e5d177a4183f6f38495d75e00e3473a0 data/deribit_trades/BTC/flow/2026-07.parquet
d634d59055d7563491518a97e1eb54dcdfe1470b2f25b719004ba8b57b4639da data/deribit_trades/BTC/flow/2026-08.parquet
407c2d48b0060c47413971184b8a805f129cbbbc727042122b0ee5c899d2419a data/deribit_trades/BTC/flow/2026-09.parquet
c15d9269696aa8fa26c81d03e6ae796c1b700f022bcf28a48bc6962beca49464 data/deribit_trades/BTC/flow/2026-10.parquet
4df329e63c07861991085d41fbe0dd06ecb1b10e5b9e1a733b80d098b4d4c54d data/deribit_trades/ETH/flow/2022-01.parquet
8ea0aa405804df02233ea1e18e49345bc8c3a716f1a9a0225f53d86e0052ea4b data/deribit_trades/ETH/flow/2022-02.parquet
22933c5f6a1295f2639eb30bfb541579fe28d58d8aa0981bc5d91ef778e0dffe data/deribit_trades/ETH/flow/2022-03.parquet
5d49ee5046104a829cc4495994487efb948edebc0c735a054aa41f27db5599e2 data/deribit_trades/ETH/flow/2022-04.parquet
8505a5a669e616ff7b91e68c9efa3ee79057d322d6ea0962d90ccb96cce7efef data/deribit_trades/ETH/flow/2022-05.parquet
ba93eb1ef1fcbd827cf614fba86a8a0a993ddb14a1c12b9767a61afce8149abc data/deribit_trades/ETH/flow/2022-06.parquet
d2c3dcdda53cacc401b2c7b71ddff77b9423f876703ec4fcaf04cba6e103fe75 data/deribit_trades/ETH/flow/2022-07.parquet
342f6b4db7f77d3f4db6faa87d53bd3e7784c00d27749ffe00edff80cd573aa0 data/deribit_trades/ETH/flow/2022-08.parquet
010d785cf068c56db4dd2cdfede50e052903c41796882372a1eeee33cf014131 data/deribit_trades/ETH/flow/2022-09.parquet
c2157541538ec94e5008d3b4b980dd382f87c24d5928ae019fbf0c93b07f71f4 data/deribit_trades/ETH/flow/2022-10.parquet
c51259ef71c0a51dbfd5c718b678033f2da9c55c98bbfbd55f5e189829aa0bc5 data/deribit_trades/ETH/flow/2022-11.parquet
504cee38692b6a127ab6f7c4ae46a7d266af5f0256e75f7a9c552f44e6b36eb1 data/deribit_trades/ETH/flow/2022-12.parquet
942b3693b374032c313877f58df1bd7639d5b904cc7d9407d918e92fc112e014 data/deribit_trades/ETH/flow/2023-01.parquet
c997856860e165727b3d97f5b613f9f9883176a4c04d7e5f9ed4399c3c716d39 data/deribit_trades/ETH/flow/2023-02.parquet
447c38b8514b7ec21f47a41cd89a5fe1684381d989b45c63fc53f49f38128776 data/deribit_trades/ETH/flow/2023-03.parquet
5d68caf2402941af8d3d53bab6302d3de018f4d9a474160aabc049637d9e5481 data/deribit_trades/ETH/flow/2023-04.parquet
d529928b6db8e32622b982086f2f50e1a748cd30a6fee5969b2b9cbf0a3ad283 data/deribit_trades/ETH/flow/2023-05.parquet
8aeb1b4b43373f8b698d13340c7d3b9eabadfeada2614ec1c2f2e6cb5948fff0 data/deribit_trades/ETH/flow/2023-06.parquet
77c28ea4d9e1ae5be46a95923370e3a502dba751a9aba456d158bedb8daaa1ce data/deribit_trades/ETH/flow/2023-07.parquet
8bbedd7a60406e0ed1eceb0784c4dc15d198c6ee7268a4e4f55ed6c06053c538 data/deribit_trades/ETH/flow/2023-08.parquet
d1308cc03a5dfeb8934a7051dddec6b9913ea1ef22c036a10438cc28db454adc data/deribit_trades/ETH/flow/2023-09.parquet
a7ef412868cc798f52433974adf18be3bf78c7909fc57fded79ebe3b9b3db02d data/deribit_trades/ETH/flow/2023-10.parquet
6931e089c4f9114a8763725e861a0457bd5a4f327ce9e1e495b5e0401ea1a0d5 data/deribit_trades/ETH/flow/2023-11.parquet
a253bd1626f7a80c17d0e79c7afd285438fbc9205c5f3d831cdf4acad19420ee data/deribit_trades/ETH/flow/2023-12.parquet
d98346bbcd4a37ce76de3aaa06c4cbf468eb30c182fe733e07e2ccce91085448 data/deribit_trades/ETH/flow/2024-01.parquet
461404fb71b556c345ae043fdfaeb944b32f7f7b0f34913b0b7ea53af100574c data/deribit_trades/ETH/flow/2024-02.parquet
32b134da40353994af85d212a97f0b3c91fc657f87d80a7722550b0ea627d00b data/deribit_trades/ETH/flow/2024-03.parquet
2b9f3923a9f9d8009252b115879e6e267e4307a703ee5a1dd6fe5957b21057c1 data/deribit_trades/ETH/flow/2024-04.parquet
132ea933bd89aad16eff5a31f37eb922966be542a25e4253b566fbe4fc9f5f57 data/deribit_trades/ETH/flow/2024-05.parquet
d6a800f520d17488f1a2ac60245d4da5b9f7f99a2f1382e99fba943be9d628d1 data/deribit_trades/ETH/flow/2024-06.parquet
68fbfd414d95286fb5850a291d8b0051e06f23941a541e4c541ca45ca51064c7 data/deribit_trades/ETH/flow/2024-07.parquet
975a0dd97771b30b39fe86af08f0fd0d11fce7e9c6ad82ec51714ccbe3a16edd data/deribit_trades/ETH/flow/2024-08.parquet
c36eb7c94163c8a6d8e6e4078e6cdefe8444dbb1de1e02798c0722d56706b1b8 data/deribit_trades/ETH/flow/2024-09.parquet
fcd41960fedbb046a42d8f726d5ec949c02631181ae9427b4bd7f7f6595882f4 data/deribit_trades/ETH/flow/2024-10.parquet
867f1a293dcdb7f05997162d75cb077b4308fbc1462c1916b070e8820da762e9 data/deribit_trades/ETH/flow/2024-11.parquet
5d776fc3c6866f0061b7593942daa77fd6de44bf439e8a4f27ae40cdf0c744e9 data/deribit_trades/ETH/flow/2024-12.parquet
d2a585e68e6748b89aec91538a618e8ba4f2be2803b871ae834cd0199a1f6ab1 data/deribit_trades/ETH/flow/2025-01.parquet
3d7f51b3610862ecc68c958bcd27033a011d89f97d6849625ecc7749434c741e data/deribit_trades/ETH/flow/2025-02.parquet
11e9a7d6bf63d48689b46c58544b6df1001fa65ea63810bf56976ccb26fae51a data/deribit_trades/ETH/flow/2025-03.parquet
37791e25c36b6a1cc18e9392931553c2c586e5c0a0ed7fc726b96891106885a0 data/deribit_trades/ETH/flow/2025-04.parquet
a23fd54c057f52d3afd3dcfdf904cceb7252aa234a405511b447aae53f74ee43 data/deribit_trades/ETH/flow/2025-05.parquet
32e554293c7efe225f230802dabda4fe03acff6ca7c4a33d9b9dce9dcc6b1f04 data/deribit_trades/ETH/flow/2025-06.parquet
d7e0593a26fe78a20468a2724c7837576137c107d084d016a7b1f93becfbef7f data/deribit_trades/ETH/flow/2025-07.parquet
639cf70319bb3ae62f484f12ba8137c6d5bba3bdc5be558b1b24fb3e052dde2b data/deribit_trades/ETH/flow/2025-08.parquet
ffb23b86df5b87a79c35c0b69e97acd75a006924a95c68cadcf5b0ad190140e8 data/deribit_trades/ETH/flow/2025-09.parquet
af97a3738c887d262ff638cac5a1d2cb9ad2ad609b1d9330203ca612ba64ab31 data/deribit_trades/ETH/flow/2025-10.parquet
ae4c7efaa362e67744b1c9811047f0a1d1812a9c8b00c72c1d4772fb3c59e4a7 data/deribit_trades/ETH/flow/2025-11.parquet
0c25a72c10eb80d3bd6a8e08aa49e93fdc137a5156885ade76c1b1a30a3c013a data/deribit_trades/ETH/flow/2025-12.parquet
2a0415b406c660c8848d1d93dbc95bc8ef917990f71bebf227630f31ade4c921 data/deribit_trades/ETH/flow/2026-01.parquet
373a92293196bfeae91fe6a25672c4b9a2ac3cc2e956cb2d04791e974e23a92e data/deribit_trades/ETH/flow/2026-02.parquet
45da9246c9c15319f8a3a00861bce51a794ba1b415d3fa05897cb72e82bb9378 data/deribit_trades/ETH/flow/2026-03.parquet
c5b0a49d5f12bb545e20702533bc6b010550c03385d7ce86f034cfd7781cdb11 data/deribit_trades/ETH/flow/2026-04.parquet
e367ce4e7ad866e58f99282ce9a7a6ca931f7e877b984afc3c064a2e75611155 data/deribit_trades/ETH/flow/2026-05.parquet
3d564976799bbeec761ea241f9fa5a9054fdda01ddffae5a768567485bacbd4e data/deribit_trades/ETH/flow/2026-06.parquet
7a54bb20f3e9912896274a511e6fbc52194047338035eef37aa305628ef57706 data/deribit_trades/ETH/flow/2026-07.parquet
453def8a069b42e784b45b392f24952349a7146d69d0ae6067806d029e497a5c data/deribit_trades/ETH/flow/2026-08.parquet
14b8b541b013505d7bff8ba6662a05ac4d9d1ca0c1d0a0387c4213ec611db544 data/deribit_trades/ETH/flow/2026-09.parquet
eba42806b54155cefee693cff0337c7d6dd6f31708856ad5ac284aa477234eaf data/deribit_trades/ETH/flow/2026-10.parquet
0cb37ea7e73b68fabacea4b0d78b0a08f4186f37433658c6078ff2ba971c7d4e scripts/run_gex_autocorr.py
d6d4ca1008b9872881c7faa44cb0659f09f25c582eb57f65526d20d21c876161 scripts/kappa_flow.py
1e199500a989cb6d6f655886bd508e2b89c58e1255d8bb8dc8e8eff3a5c9a138 scripts/run_dealerflow.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
6ca16dedc98b89f2dfee199c2f06936db2b16005aac65493a500f20797ab5abe lab/exposure.py
4b2b2b727fe5bcb2aa1457b4c0550f539d162e18a05828b70f116bd509da7e81 tests/test_gex_autocorr.py
```
