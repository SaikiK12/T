# PREREG: gex_close_v1 (R539). Does the S&P 500 close continue the day's move when dealers are short gamma, by SqueezeMetrics' own GEX?

- **Registry id:** R539
- **Family:** options (`registry/lane_families.csv`).
- **Origin:**
  - The owner's remark of 2026-12-02 (CLAUDE.md rule 16): climb the method's highest rung the data allows.
  - Rung d of `docs/methods/gex.md`, which is M451 (`registry/methods.csv:357`). M451 is "blocked for data"
    because it was written before the lab held SqueezeMetrics' GEX (held since 2026-11-06,
    `docs/provenance/squeezemetrics.json`).
- **Code:** `scripts/run_gex_close.py`, which uses R528's loader `scripts/run_closing_momentum.py` unchanged. Tests:
  `tests/test_gex_close.py` (4 OK before the freeze).
- **Run:** `python scripts/run_gex_close.py --run`. It verifies this file and every input hash before reading a row.

## What the lab and the field already know
- **The best evidence.** Baltussen, Da, Lammers, Martens (JFE 2021, Table 7), on S&P 500 futures 1996-2020: the last
  half hour's return on the rest of the day has slope 6.63 (t 4.78, R² 3.58%) when the previous day's net gamma is
  negative, and 0.82 (t 1.03) when it is positive. Their extension to 2020 uses SqueezeMetrics' GEX
  (`research/intake/idea_wave8_20261112.md:56-63`).
- **R528** read the unconditional version on ES at hourly resolution: NULL (rule B +0.78 bp at 1 bp, t 0.76,
  2018-2026; `experiments/closing_momentum_v1/FINDINGS.md`).
  - Its target series (15:00-16:00) and its signal were read then.
  - **The split by GEX has never been computed.** That is what this round adds.
- **The original source.** SqueezeMetrics' white paper fixes the dealers as long calls and short puts by assumption.
  Its own evidence is a scatter (`docs/methods/gex.md` section 1).

## Mechanism
- Dealers short gamma (GEX < 0) must buy after a rise and sell after a fall to stay hedged. Much of that rebalancing
  lands near the close.
- So on the day after a negative-GEX close, the day's move to 15:00 should continue into 16:00 more than on other
  days.
- **The barrier is none:** the effect is published and the data is public. The post-publication window is the test.

## Data and variables (per New York trading day d; R528's filters unchanged)
| Name | Definition |
|---|---|
| x | ln(C15 / C16 of the previous day), in %: the day's move to 15:00 New York |
| y | ln(C16 / C15), in bp: the last hour |
| neg | SqueezeMetrics' GEX of the previous trading day < 0. It is published after each close, so it is known by 15:00 on d |
| s | sign(x): the rule holds s from 15:00 to 16:00, at a cost of 1/2/3 bp round trip (MES, R528's) |

- **ES.** `data/databento/es_1h/` (ES.v.0 hourly, 2010-06..2026-11-20).
- **GEX.** `data/squeezemetrics/DIX_20261106.csv` (2011-05-02..2026-11-05).

## Windows
- **Replication: 2011-05-03..2020-05-29.** It lies inside Baltussen's sample. It is a baseline: does our data
  reproduce the published result? It decides nothing.
- **Post-publication: 2020-06-01..2026-11-06.** It decides.
- **Negative-GEX days, counted before the freeze** (features only, no return read): 180 in replication and 167
  post-publication. By year: 2020 31, 2021 16, 2022 104, 2023 23, 2024 1, 2025 9, 2026 9.

## Trials (3; gate 0) and decision (frozen)
- **T1, mechanism.** The post-publication OLS slope of y on x on neg days (Newey-West lag 5).
  - **CONFIRMED** if t ≥ 2.0 and the slope exceeds the slope on the other days.
  - **REVERSED** if t ≤ −2.0.
  - **NULL** otherwise.
- **T2, money.** The rule on post-publication neg days.
  - **PASS** if the 1 bp mean has Newey-West t ≥ 2.8, the 2 bp mean is > 0, and both halves (by date) are > 0. These
    are R528's bars.
  - **FAIL** otherwise.
- **T1m, size against our own baseline (L079).** The correlation of x and y on neg days, post-publication, against
  the replication window's correlation ρ_R.
  - **DECAYED** if the post-publication 95% upper end (Fisher) is below 0.5 ρ_R.
  - **HOLDS** if its lower end is above 0.5 ρ_R.
  - **UNDECIDED** otherwise.
  - **NO_BASELINE** if ρ_R ≤ 0.

**Reported, deciding nothing:**
- the replication window's results, and the flag "replication reproduced" (t ≥ 2 and a slope above the other days');
- the bottom GEX decile instead of GEX < 0;
- the slope on all days;
- by year: count, mean net and the best year's share of the total;
- costs at 1x/2x/3x.

## Size, power and forecast (written before any y was split by GEX)
- **Size (assumed from Baltussen).**
  - R² 3.58% means a correlation of about 0.19 for the last half hour.
  - The last hour adds 15:00-15:30. If that half hour is noise of the same variance, the correlation falls to about
    0.13.
  - A typical 1% day then gives about 6-10 bp in the last hour, against 1 bp of cost at MES. On the owner's
    perpetuals (trade.xyz, about 9 bp round trip at taker) the edge would mostly go to fees.
- **Power (post-publication, n about 167).**
  - At ρ = 0.13 the expected t is about 1.7. Shrunk by half, it is about 0.8.
  - P(t ≥ 2) is about 0.37 at full size and 0.12 at half size, so about 0.25 on a mix.
  - T2 at t ≥ 2.8 is about 0.1 at full size.
- **Why the round is still worth it under 50% power.**
  - The cost is under an hour on held data.
  - The replication baseline tells whether our data reproduces the field's best GEX evidence: power about 0.4-0.6
    at ρ ≈ 0.13 with n = 180.
  - T1m compares sizes against our own baseline, which has more power than a sign test.
  - It is the first test in the lab of the original quantity on its own market.
- **Forecasts** (`registry/forecasts.csv`):
  - F069, P(T1 CONFIRMED) = 0.10. The options base rate is 0/14 (about 0.06); the JFE result on the same GEX source
    lifts it; power is about 0.25.
  - F070, P(replication reproduced) = 0.55.
  - F071, P(T2 PASS) = 0.03.
  - F072, P(T1m DECAYED) = 0.30.

## Pre-mortem: "it failed because…"
1. **The last hour dilutes the last half hour** (Baltussen's window). Minute bars would fix it; they cost $9.7-21 at
   Databento (R528), which is the owner's decision.
2. **2022 carries the post window** (104 of 167 days). One year can carry any result, so the by-year table and the
   best year's share are reported.
3. **SqueezeMetrics' sign convention is an assumption.** Some days may be misclassified.
4. **x starts at the previous 16:00 close** and includes the overnight move, as in R528's rule B. Baltussen's "rest
   of day" is the same span to 15:30.
5. **GEX < 0 is rare after 2023** (19 days in 2024-26), so any money rule has little supply now.

## Inputs (sha256)
```inputs
b6fcafde29137a09af1fe508d5b0366cdb376511911db163d5dae063703b3638 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2010-06-06T000000Z_2010-07-01T000000Z.csv.zst
f5019d854b99043b38c5a938e5fecc6a39b71a4bc344302cf7a6ac38b7066fcb data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2010-07-01T000000Z_2011-01-01T000000Z.csv.zst
6e0482a05d4d7168d7c0e7f61ebf701ff62eaf8f4e1a7467754b47343f0535d9 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2011-01-01T000000Z_2011-07-01T000000Z.csv.zst
d1b45f482c50839e480815def7f05bba554c2a70d69006d07738e55115f5b0fe data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2011-07-01T000000Z_2012-01-01T000000Z.csv.zst
0e7520ab8e2541246930297371215b808f064fea5ffe3c63e274cf902eb8dd1d data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2012-01-01T000000Z_2012-07-01T000000Z.csv.zst
863cc1b63bb9fe10afe100e50b1f79e7b938c1bcf4a1c6c7144dfafbdc86ff7a data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2012-07-01T000000Z_2013-01-01T000000Z.csv.zst
e3a7de8b70a0f911c9cf74b56df9d7e9eb2e40f8d9a5dae42c00895f17c97eb9 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2013-01-01T000000Z_2013-07-01T000000Z.csv.zst
9e2ea6730f478ec55548bfa7fe3df7f51448395baf1b20d8c8df1de6c58cb0ea data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2013-07-01T000000Z_2014-01-01T000000Z.csv.zst
d9e9828e72347fd5440c6867c589a5226c327fc2416e4f3bd6a7edd413978133 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2014-01-01T000000Z_2014-07-01T000000Z.csv.zst
873027ba0b67582251482e83b484495a2830dc1410179d1ac49ad5dfb4e724fc data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2014-07-01T000000Z_2015-01-01T000000Z.csv.zst
aac862571da3d38ab191d9f3c1ef1f10adf4916f68d1909f235890204b180fad data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2015-01-01T000000Z_2015-07-01T000000Z.csv.zst
79a00a390e44105da8883d9ba5dbc0936ce7bd3dd002e7c5dd37b0cae3bb39e0 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2015-07-01T000000Z_2016-01-01T000000Z.csv.zst
8a72cd673123dcc667a7c7be9285216225114939029da707aecb49d46e63e826 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2016-01-01T000000Z_2016-07-01T000000Z.csv.zst
d706402033b715888ddee3ec08858c02f3586594c89429ef5263adc9ac0bd812 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2016-07-01T000000Z_2017-01-01T000000Z.csv.zst
f1bfbaad14b40ca49016c136a4dd88424a86f307f058624c595614249c339d15 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2017-01-01T000000Z_2017-07-01T000000Z.csv.zst
fc0bd4381a4288f1dcef43f0f8b0cc6dfc3f6df4edeeff3a80852a6cc75a597b data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2017-07-01T000000Z_2018-01-01T000000Z.csv.zst
38f904707f13fc7be83bec038f19206a030f0c02fcff36ab5d64c78c59576a41 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2018-01-01T000000Z_2018-07-01T000000Z.csv.zst
113ee0a3000f6152e3aca9fd1cc0a66f9db455422f9818e5b9d60ed71a0de47d data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2018-07-01T000000Z_2019-01-01T000000Z.csv.zst
4087638fa71cd4eb85e4ee3fb97d960c9cf6e564cd80c8ac794a65603b552c26 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2019-01-01T000000Z_2019-07-01T000000Z.csv.zst
154fc62ae560fa6081f3ffcc7af985d34b2e308ad2211b1a4c4021f262dd1137 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2019-07-01T000000Z_2020-01-01T000000Z.csv.zst
37305e57addea098d04323c760eab7196faafee146098cd064098d317501ab8c data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2020-01-01T000000Z_2020-07-01T000000Z.csv.zst
32477c22a435360c5ebfe0c193df5798cdfb43fcdf503b28f57b128d26a93e44 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2020-07-01T000000Z_2021-01-01T000000Z.csv.zst
e1dad3f4e9ba3b5d304e8e70d886f597ed534d5a84a173f2f9e31236848a6baa data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2021-01-01T000000Z_2021-07-01T000000Z.csv.zst
6859dc09cb7f3c35949987a04b1e94b508f2dd60e3c158f3ac425d02ed50666e data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2021-07-01T000000Z_2022-01-01T000000Z.csv.zst
151468cf83f38d6fa236cc9d5f18dbe4dd3cc9840f45b29163bf6ab23ae91674 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2022-01-01T000000Z_2022-07-01T000000Z.csv.zst
6ae6614ee5dc88893e0d933701dc65db5b63c91eede85a235e8deec8bff8675b data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2022-07-01T000000Z_2023-01-01T000000Z.csv.zst
f2020c749e967b82400067cdacc5e75dacdec50e0b5bc55f02583d34a1755cf1 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2023-01-01T000000Z_2023-07-01T000000Z.csv.zst
501dc084be15398be8419865488ae815d351285ed7ae70045e7bc215d5b773fa data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2023-07-01T000000Z_2024-01-01T000000Z.csv.zst
637cfa7cf84fcf2c1a79a61a5c56ede8e10626479e9181c4462ab07187570c45 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2024-01-01T000000Z_2024-07-01T000000Z.csv.zst
9098c5d859b89ed6d698ce85f236ff596b49587b0e164ea5d97947c71d5a56f3 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2024-07-01T000000Z_2025-01-01T000000Z.csv.zst
8027f3cf4c91a04f8fad2f1bf3cc0e3a69e09aa5af4a12ac1be6a9947ce3a56c data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2025-01-01T000000Z_2025-07-01T000000Z.csv.zst
4a2bebf0531ee72b95a76b976cffe30e7002048fe7efb8edcbe76649f164014d data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2025-07-01T000000Z_2026-01-01T000000Z.csv.zst
79b79e6354203698e76c1a71f42dc1d9f534b315da6013631074e9cd1abe3238 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2026-01-01T000000Z_2026-07-01T000000Z.csv.zst
9dc63ee80f13f7f1e2c2b5b06fb22dc1e1ee1eac7b0277c384ec6001cb1c5e24 data/databento/es_1h/GLBX.MDP3_ES.v.0_ohlcv-1h_2026-07-01T000000Z_2026-11-21T000000Z.csv.zst
17763aa98650afc11086245d477d8c07a429287b9316bc3197494c961b896f0e data/squeezemetrics/DIX_20261106.csv
35253120ddafeb8a9434958c60856b6fd382ca409df343b69ba0e94c657ac9cf scripts/run_gex_close.py
5b1633b0fe2922c0afd6717c0e0624f29f55f571d3f00f0f18618c28a6d7db37 scripts/run_closing_momentum.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
```
