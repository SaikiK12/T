# PREREG: kappa_amplify_v1 (R538). Does dealer gamma from Deribit taker flow change the price impact of order flow, and does it turn the net premium into a signal?

- **Registry id:** R538
- **Family:** options (`registry/lane_families.csv`).
- **Origin:** the owner's request of 2026-12-02 07:46 UTC (`docs/OWNER_LEDGER.md`): mix GEX with the net premium
  in a quantity of my own. The derivation, the Fermi and the discovery read are in
  `docs/reviews/feedback_number_20261202.md`.
- **Code:** `scripts/kappa_flow.py` (features) and `scripts/run_kappa_amplify.py` (trials), with
  `tests/test_kappa_flow.py` and `tests/test_kappa_amplify.py` (7 OK before the freeze).
- **Run:** `python scripts/run_kappa_amplify.py --run`. It calls `verify()` on this file, then checks every input's
  sha256 against the block below, before it reads a row.

## Question and model
In one hour, r = λ (F + D) / (1 − κ), with κ = 100 λ (−GEX per 1%) and D the dealers' hedge of the hour's option
trades. To first order, the slope of the return on any flow f is β (1 + κ). If dealers re-hedge as the model says,
the interaction of flow with the dealers' short gamma has a positive slope of known size.

## Data (fixed)
- **Options.** Deribit BTC and ETH option flow, hourly, with the taker's side: `data/deribit_trades/<CUR>/flow/`,
  2022-01..2026-10. Rows from 2026-10-01 are dropped by the code.
  - Positions accumulate from the first held file. By the room audit, positions are complete for every option alive
    from 2023-01-01 (`docs/reviews/room_20261202/audit_flow_hourly.md`, section 4).
- **Perp.** Binance BTCUSDT and ETHUSDT hourly klines, `data/klines_1h/`, to 2026-09-30.

## Variables (per coin and hour h; `scripts/run_kappa_amplify.py`, docstring)
| Name | Definition |
|---|---|
| r | Perp log return over the bar opening at h, in bp |
| r1 | The same for the next bar |
| qv | Mean hourly quote volume over the 720 bars before h (at least 600 valid) |
| f | Net taker flow of the bar / qv |
| fD | D_usd / qv, where D = Σ (taker buy − taker sell) × BS delta at the price at h and the hour's own IV |
| g | −GEX per 1% at h / qv. GEX = Σ (−taker position) × BS gamma × S² × 0.01 at the last IV from earlier hours within 7 days, else the same-expiry median. IV 0 or ≥ 300 counts as missing. g > 0 means dealers are short gamma |
| L | The Kyle λ of the 720 bars before h, × qv. It is a liquidity control |

## Windows
- **Discovery: 2023-01-01..2023-12-31.** Read before this freeze; its numbers are quoted below.
- **Validation: 2024-01-01..2026-09-30.** It decides.

## Trials (4; gate 0)
All are pooled over the two coins: intercepts and control slopes per coin, one common slope on the tested term.
Errors are Driscoll-Kraay: moments summed within each hour, then Newey-West with lag 24.
- **T1, amplification of perp flow:** r = a_c + b_c f + p_c f·L + γ f·g. Tests γ.
- **T2, amplification of the option hedge flow (the owner's mix, contemporaneous):**
  r = a_c + b_c f + p_c f·L + q_c f·g + d_c fD + φ fD·g. Tests φ.
- **T3, the mix as a next-hour signal:** r1 = a_c + b_c f + d_c fD + φ fD·g. Tests φ.
- **T1m, the model's own size:** each coin's own T1 slope against the model's slope at s = 1,
  γ*_c = b̄_c × 100 × median(L_c). Here b̄_c = b_c + p_c × median(L_c), from the coin's own T1 fit on the window.

## Decision (frozen)
- **T1 and T2:**
  - AMPLIFIES if the pooled t ≥ +2.5 and both coins' own estimates are > 0;
  - DAMPS if t ≤ −2.5 and both are < 0;
  - NULL otherwise.
- **T3:** CONTINUES or REVERSES by the same rule; NULL otherwise.
- **T1m:**
  - REJECTED if, for both coins, the upper end of the 95% interval of the coin's slope is below 0.3 × γ*_c;
  - CONSISTENT if, for both coins, it reaches 0.3 × γ*_c;
  - MIXED otherwise.
  - 0.3 is the low end of the assumed share of the market's flow that Binance's flow stands for.

**Reported, deciding nothing:**
- the same trials with GEX from positions without block trades;
- the same trials without options under 24 h to expiry in G;
- T1 by calendar year, with the best year's share;
- each coin's ratio of observed to predicted (s = 1), with its 95% interval.

This lane computes no P&L. A money lane would need its own PREREG.

## Discovery numbers (2023; `experiments/kappa_amplify_v1/discovery/discovery.log`)
| Trial | Pooled coef (t) | BTC | ETH | Rule |
|---|---|---|---|---|
| T1 | −97.0 (−1.61) | −12.6 (t −0.06) | −102.6 (t −1.81) | NULL |
| T2 | −148.0 (−0.71) | −1,057.7 | −138.5 | NULL |
| T3 | −59.2 (−0.24) | −3,525.8 | −22.1 | NULL |
| T1m | — | ratio −0.013 [−0.431, +0.405] | ratio −0.070 [−0.146, +0.006] | MIXED |

- The model's slope at s = 1 is 955.9 (BTC) and 1,463.6 (ETH).
- About 20 specifications were tried in discovery (the log). Their t on the interaction ranged from −4.5 to +2.3,
  and the sign depended on the scaling. This frozen form is λ-free and has a liquidity control.

## Supply and power (written before the validation read)
- **Supply.** About 24,100 hours per coin in validation, against 8,760 in discovery.
- **T1.** If the discovery effect holds, the expected t is −1.61 × √2.75 = −2.67. Shrunk by half (Thorp), it is
  −1.33. P(|t| ≥ 2.5 with both coins agreeing) is about 0.15, mostly in the DAMPS direction.
- **T1m.** If the true ratio is about 0, BTC's 95% half-width falls from about 0.42 to about 0.25 of γ*. ETH already
  rejects in discovery. P(REJECTED) is about 0.55; it is lower if the true ratio is about 0.2.
- **T2 and T3.** In discovery both are NULL with |t| ≤ 0.71, so power against a model-sized effect is unknown.
  P(a non-NULL verdict) is about 0.05 each.

## Forecast (`registry/forecasts.csv`, the same hour)
- **Base rate:** options 0/14, about 0.06 with Laplace.
- **F063:** P(T1 = AMPLIFIES) = 0.04. The prior (0.06) is cut by the negative discovery.
- **F064:** P(T1m = REJECTED) = 0.50. It is a size test, not a lane pass. The evidence that lifts it above the base
  rate is ETH's discovery interval, which tops out at +0.006 of γ*.
- **F065:** P(T2 or T3 not NULL in the model's sign) = 0.05.

## Pre-mortem: "it failed because…"
1. **g follows the volume cycle:** low volume means high g. L absorbs liquidity only if the past λ tracks it; if not,
   a liquidity regime reads as feedback. Both coins must agree, and the by-year table is reported.
2. **Makers are not dealers.** With block trades, the side recorded as taker may not be the customer. The no-blocks
   G is reported.
3. **Gamma near expiry explodes.** The Friday 08:00 hours could carry the slope. The variant without options under
   24 h is reported.
4. **Crashes dominate** (2024-08-05, 2025-10-10). A few hours could carry the slope. The by-year table exposes it.
5. **Binance flow is not the market's flow.** T1m uses the low end s = 0.3, so a CONSISTENT reading is a strong
   claim, and REJECTED needs a small upper end.

## Inputs (sha256)
```inputs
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
de1f1d19827126a456e164707d2e149e6987207dacde8d685ee19a2d04303aec data/klines_1h/BTCUSDT.parquet
655c54b706f64320c940cef2765eed554ebfc4c1a276e382267b78d147b05419 data/klines_1h/ETHUSDT.parquet
d6d4ca1008b9872881c7faa44cb0659f09f25c582eb57f65526d20d21c876161 scripts/kappa_flow.py
17a0fccbd9152684e0f17e7dd364e8c1476d0b8c2ad3db3eb8294ed205c35d3b scripts/run_kappa_amplify.py
1e199500a989cb6d6f655886bd508e2b89c58e1255d8bb8dc8e8eff3a5c9a138 scripts/run_dealerflow.py
6ca16dedc98b89f2dfee199c2f06936db2b16005aac65493a500f20797ab5abe lab/exposure.py
```
