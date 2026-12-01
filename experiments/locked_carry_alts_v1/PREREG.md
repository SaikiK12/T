# PREREG: locked_carry_alts_v1 (R536). R335's locked cash-and-carry on the eight altcoin COIN-M quarterlies

Freeze with `lab.prereg.freeze()` before the first statistic. Never edited afterwards; a change is a new lane.

- **Registry id:** R536
- **Method M244:** dated-futures cash-and-carry: buy spot, short the coin's inverse quarterly, hold to expiry.
  - R335 measured BTC and ETH and left "altcoin quarterlies" open (`experiments/locked_carry_v1/FINDINGS.md:123`).
  - This lane measures the eight altcoins whose quarterlies are held in `data/coinm_1h`.
- **Why now:** the owner's request of 2026-12-01 ("jveux juste rien rater") led to an audit of what the lab left open
  (`docs/reviews/miss_audit_20261201.md`). This item ranked first by P × value ÷ cost (§5 there).
- **Owner (single writer):** this Claude session.
- **Date registered (UTC):** 2026-12-01
- **Code:** `scripts/run_locked_carry_alts.py`. It imports every pricing and engine function from
  `scripts/run_locked_carry.py` (R335) unchanged.
  - `--run` calls `verify()` on this file, then checks every input's sha256 against the block below before it reads a
    price.
  - Tested in `tests/test_locked_carry_alts.py` on invented numbers (the per-coin start, the per-coin checks, the lane
    verdict). R335's own tests (`tests/test_locked_carry.py`) cover the engine.
- **Gate: 0, on seen data.** R301 (qbasis_v1) read these COIN-M hours as a cross-sectional signal in 2021-01..2026-09.
  No altcoin lock, excess or locked yield has been computed by me before this freeze. I have read only the contract
  file names (which expiries exist) and the BTC/ETH reproduction below.

## What the author has seen
- The file names in `data/coinm_1h`: ADA, BCH, DOT, LINK and LTC list quarterlies up to the 2025-09-26 expiry. BNB,
  XRP and SOL list them through 2026-12-25. SOL's first quarterly in the folder expires 2024-09-27.
- **Reproduction (2026-12-01, before this freeze).** R335's six BTC/ETH rules, recomputed with spot from
  `data/spot_1h` and the T-bill refetched today by `scripts/fetch_macro.py`, equal R335's `results/summary.json`:
  locks, excess at 1x and 2x, and years ahead at 2x, on every rule (BTC h3%: 11 locks, +6.08 / +5.58, 5 years).
  R335 read spot from `data/binance_spot`, which is not in this container.

## Data
- **Futures:** `data/coinm_1h/{COIN}USD_YYMMDD.parquet`, Binance COIN-M hourly klines (`docs/provenance/coinm_1h.json`).
  Contracts that expired before 2021-01-01 are not opened; rows before 2021-01-01 are never read (R335's loader).
- **Spot:** `data/spot_1h/{COIN}USDT.parquet`, Binance spot hourly klines (`docs/provenance/spot_1h.json`). USDT is
  taken at one dollar. These files carry a trade count, so R335's loader also drops spot bars under 10 trades. The
  BTC/ETH reproduction shows that this changed nothing there.
- **T-bill:** `data/macro/ust_3m.parquet`, FRED DGS3MO, refetched 2026-12-01 (FRED serves its latest vintage), used
  from two days after its date.
- **Window:** bars opening 2021-01-01 00:00 .. 2026-09-30 23:00 UTC, as R335.
- **Each coin's own window** starts at its first hour in the window with a quarterly bar of at least 10 trades. The
  start uses trade counts only, no price.

## Rule (R335's, unchanged)
- Eligible contracts: 14 to 200 days to expiry (08:00 UTC on the contract date), both closes present.
- Gross locked return g = F/S − 1. Net n_m = g − m·c, with c = 25 bp for the round trip at 1x (spot taker 10 bp in and
  out, futures taker 5 bp).
- Locked yield y = n_1 · 365/τ; excess e = y − r_t.
- Engine, per coin and hurdle h ∈ {0, 3, 6}%/yr: in cash, lock the eligible contract with the highest e once e ≥ h;
  hold to expiry; then cash until the next lock. Decisions at 1x; books at 1x, 2x and 3x.
- Accounting: cash earns the T-bill; a lock's log(1 + n_m) is spread evenly over its hours; a lock running at
  2026-09-30 counts pro rata.

## Decision
- **Per coin, at h = 3%** (R335's primary hurdle), R335's two checks on the coin's own window:
  1. the excess over the T-bill is at least +1.0%/yr at 2x costs;
  2. the excess at 2x is above 0 in at least half the coin's calendar years (rounded up).
  Both pass: **USEFUL**. Otherwise **NOT_USEFUL**.
- **Lane verdict:** **DATA_PASS** if at least one coin that still lists quarterlies (BNB, XRP, SOL) is USEFUL;
  otherwise **NULL**. ADA, BCH, DOT, LINK and LTC are reported with the same checks, as history: they cannot be
  traded now.
- **What DATA_PASS does:** the USEFUL listed coins join R335's proposed live offer board (an hourly alert when a lock
  beats the T-bill by 3%/yr at 1x). It authorizes no order. A forward paper design needs its own PREREG.
- **Reported, not decided:** h = 0 and 6%; 1x and 3x; by year; each lock against the T-bill actually paid; the
  calendar of the best offer (percentiles and shares of hours at 0, 3, 6 and 10%); and, new here, the trade count of
  each lock's entry bar and the number of entries on bars under 50 trades.

## Null, power and supply
- **No null distribution.** Each lock's return is fixed at entry by g and the costs, as in R335. The uncertainty is
  whether the offer existed at executable prices and whether it will come again.
- **Power:** not a test against noise, so no power.
- **Supply of chances:** R335's BTC h3% book made 11 locks in 5.75 years (about 2 a year). An altcoin with fewer
  traded hours will have fewer. The locks per coin and year are reported.

## Break-even
- The 1x cost assumes taker fees only. Altcoin quarterlies are thinner than BTC's, so their real slippage is unknown.
  That is why the decision is at 2x (50 bp round trip), and 3x (75 bp) is reported.
- A lock with g below 25 bp at 1x cannot enter at any hurdle ≥ 0 after costs, by construction.

## Forecast (Ioannidis; `registry/forecasts.csv` the same hour)
- **Family pass share:** carry 16 of 29 decided (55%, `scripts/base_rates.py`, 2026-12-01).
- **Prior and P(DATA_PASS):** 0.55, the family's base rate.
  - For a lift: R335 found both BTC and ETH USEFUL.
  - Against a lift: thin altcoin bars, SOL's short history, and a 2x cost that may still be too low for these books.
  - So no lift is taken.
- No PASS here moves money, so the CLAUDE.md block rule is not engaged.

## Pre-mortem (written before the run)
1. **Stale futures closes.** On a thin hour the quarterly's last trade can be minutes old while spot has moved, so F/S
   looks rich when it was not executable. R335's 10-trade floor mitigates this. The entry-bar trade counts are
   reported; if most USEFUL locks entered on bars under 50 trades, the FINDINGS says the result is not executable.
2. **One bull year.** Altcoin basis was rich in 2021. The half-of-years check guards against one year carrying a coin.
3. **Short histories.** SOL has two years. Half of two years is one year, a weak check; the FINDINGS says so.
4. **Delisted contracts.** Five of the eight coins cannot be locked today; they are history only and decide nothing.
5. **The T-bill vintage.** FRED's latest vintage replaced R335's file. The BTC/ETH reproduction matched exactly, so
   the change is assumed immaterial.

## Not measured here
- Venue default or a withdrawal freeze; USDT against the dollar; the settlement index against the spot sale after
  expiry; fees above the taker assumption; slippage on thin quarterlies; account access by country; rolls and early
  exits.

## Multiplicity
- **This lane:** 24 trials (8 coins × 3 hurdles).
- **Program trials before R536:** 9,785,797 (`lab.registry.program_trials`); 9,785,821 after.

## Stop rules
- One run. New coins, hurdles, cost levels, rolls or early exits after seeing the results are a new lane.
- If an input hash fails, nothing is computed.

## Outputs
`results/summary.json`, `results/locks.csv`, `results/calendar.csv` and `run.log`.

## Inputs
```inputs
633ed8117d84308abbc01cac1ebe60c1e59c3374d3072f5550cd505df2ad151f  data/coinm_1h/BNBUSD_210326.parquet
e3d0886af2b465061ea8cebbf658765f90307a4138f5013c6ecb79542af403f7  data/coinm_1h/BNBUSD_210625.parquet
4aecaf2222e44da16b15183b06e53088a5f1106cbaa8d40f2662a7be55a4d281  data/coinm_1h/BNBUSD_210924.parquet
46b5f269760133b74c186590ab97e2ec5c77a34f720d2797b50246fe4152d867  data/coinm_1h/BNBUSD_211231.parquet
e30a05b0e827ddbb8e954d523caf95c1cbb2cd95ce2cb9fc30b4188ae5c658b4  data/coinm_1h/BNBUSD_220325.parquet
d3ce21caf0d58595fe6084dc17c2b1795f821ea344657fc536dbc9f8993a3acb  data/coinm_1h/BNBUSD_220624.parquet
845cc20cf0f6b2a830b490b788131ef4b065e63565f5bb2110d24a1dfc90fffd  data/coinm_1h/BNBUSD_220930.parquet
bd56822a44a67ef6e8f7fbf3fa33baa79c543ef3d65dca603a7f44dd059e4f37  data/coinm_1h/BNBUSD_221230.parquet
805ecc465e16cd93c21f2bada0593b330eeb9c5bbee0f05d91e2e833bf3732b0  data/coinm_1h/BNBUSD_230331.parquet
fe9e8f539695cb9aa1d8cd3788c77cbe0175a2a71f19332e0fb1e0cc19cce773  data/coinm_1h/BNBUSD_230630.parquet
ac8300e51b806a9f324a5b55d9c886db80e9190a480e0effb25d5b84f4f48ef3  data/coinm_1h/BNBUSD_230929.parquet
14aaf972f67060773f4c8217c50ff7f92b3c3b842a6c2db0e0da700284ffa736  data/coinm_1h/BNBUSD_231229.parquet
1ed658bb72cda11224781e49a9bb310416f83992fcc60ddbbc35a5cad2069cee  data/coinm_1h/BNBUSD_240329.parquet
940924c9d6bb8b167a4774d8c9c6f3adac52ea89cf571340b0d10c604186ed2d  data/coinm_1h/BNBUSD_240628.parquet
bbb2b9355a40df0980cb2832e852becd9c6aa501971de7598aab0ed7a969354d  data/coinm_1h/BNBUSD_240927.parquet
62a45a1e62976aeecfd6a7895a815d1e80b7dfeb85363bc15e3046d59171f754  data/coinm_1h/BNBUSD_241227.parquet
8b459aad86851c2ef37f4596b0a07069d959f4f9954b80c2d6c7ed7880b4c801  data/coinm_1h/BNBUSD_250328.parquet
fa0c19a4762267ff447f67a72619f66a3c0b4e9190e821847c3445165276e453  data/coinm_1h/BNBUSD_250627.parquet
227c22247950bccbd8de6b5ea88c0006d82018da5f7b3621ea9181873d1c043e  data/coinm_1h/BNBUSD_250926.parquet
806c12a876833e39a8ce0483af22f3ecf59ac362e4df6fef9139a5799cb8ae87  data/coinm_1h/BNBUSD_251226.parquet
1fa3d075e4f9092fb1993f7e683b1b61dd3e85ddd58ca8e70f3f19324d653597  data/coinm_1h/BNBUSD_260327.parquet
7733ce6fc74fabd92fdc725fe433d664bc97c90f1c5b7cfe600069925adf1b62  data/coinm_1h/BNBUSD_260626.parquet
8f2d43ae557cd1c3480d36bd4757c4862aab52955d3164fcde72a75071227f7d  data/coinm_1h/BNBUSD_260925.parquet
c27f330f4d26f449f24a7a9c81e76351ce134e6038b98b5bda06ad13fcff8cea  data/coinm_1h/BNBUSD_261225.parquet
fa87d016750142e984de858720675dfd91c7a4bb5e7c30700a232d510254165e  data/coinm_1h/XRPUSD_210326.parquet
e432440ba84424bda09bfd4ef41786532b6256b56ef801161238e40fa1a6b0fe  data/coinm_1h/XRPUSD_210625.parquet
d65bbe7f9cae4b81a4b1089f4f757c83f700815232fe683b7977c4190bfc1525  data/coinm_1h/XRPUSD_210924.parquet
eefd9d0a9479688b4a9533176b39206003d0e7df78fb9907e0644657c539e7d1  data/coinm_1h/XRPUSD_211231.parquet
751b3e97fc383a9c83e2d8f995555f71ffbbd99166824dbbab01017773fd2d19  data/coinm_1h/XRPUSD_220325.parquet
003daa6c5456fb38b9c24b65ae401cd21a4c730cb7525252f441fb54addaaaa4  data/coinm_1h/XRPUSD_220624.parquet
2ac44baa9b8e4ef7e4dce23a35c20fa103fbb38b628400ea13325dfde7db82c9  data/coinm_1h/XRPUSD_220930.parquet
65753eafd96e4f0a261cba019b8c48b734295c8ddae94485821bd4a18e2db27d  data/coinm_1h/XRPUSD_221230.parquet
c5ac9e2fac7c953de4dfdf6b9695f6575e8c31a4c131756d796c904b924c5c29  data/coinm_1h/XRPUSD_230331.parquet
8d94ea598bd77ded279c56c614f44b3379459a277a284b8a44f45e0cb27cb3ae  data/coinm_1h/XRPUSD_230630.parquet
46437506577f8c29fec62cd5719ae643de286be9c28d6fce3871f8494a4e5b5e  data/coinm_1h/XRPUSD_230929.parquet
8650601f25fc04a895f0a256bf9f08a0e63f8c77150038c4fd3c2365620d99e4  data/coinm_1h/XRPUSD_231229.parquet
50c9d02fa33d331d5e992f33ab00c90d9863e5c890547e08d4a2c52d42481f0f  data/coinm_1h/XRPUSD_240329.parquet
2e0a2d67555c78353111ac40b822c1b01805ad69f837c30350275eab484295e5  data/coinm_1h/XRPUSD_240628.parquet
a2293a3b38a0fe44173d2c9420c2e767f0a96fa3ce599bbed8b76ad2121dd9c2  data/coinm_1h/XRPUSD_240927.parquet
1f053a0f0c83bef6ac0ad8116f4167fceaf16b24558aa7a5e89db950e37a27c7  data/coinm_1h/XRPUSD_241227.parquet
a1fce6149a6237a17a7d8dd5c593b100666d5dc63122ef408cb42d457548b5c0  data/coinm_1h/XRPUSD_250328.parquet
0a8c4787a82f368c9e038f6968e5079990471436dbfc3e74d62b6b404608646a  data/coinm_1h/XRPUSD_250627.parquet
f165f61fd2171f074ce4e343a158641206277f562952f5125dd628da887414a9  data/coinm_1h/XRPUSD_250926.parquet
2fb251ebf1bf52af840c728f6438f1132816186a3a41aac0572e293ae728fc41  data/coinm_1h/XRPUSD_251226.parquet
f70439cb36de4cb4f43ea0711a67363a36fdf54e072d7708d357a4996d38cce9  data/coinm_1h/XRPUSD_260327.parquet
524567bb9b2723cf938ac07c99b85ececae304d0b36cde46f479db55eda4310a  data/coinm_1h/XRPUSD_260626.parquet
8e6282b4cd3fe2d5decfeec5c0e00c55a50f9cf914b233e67fe2819378fb4cd6  data/coinm_1h/XRPUSD_260925.parquet
ea50d8b048c5b973f3e57b54c2081e2331cfca14e50570da7c29d6aae0a7f95e  data/coinm_1h/XRPUSD_261225.parquet
79eb66dcccb1cf60e6854b73587794c48f399bd8b153dd2ee24e08fe1cc53546  data/coinm_1h/SOLUSD_240927.parquet
64208ea9c8a9741840a15914c2f3118b0d4335c7d9b24102b2474f6dbf6f49f4  data/coinm_1h/SOLUSD_241227.parquet
201837fd1dd9e80aa54aed380ed8325880cd4b830b8a22b07035b556180f65b5  data/coinm_1h/SOLUSD_250328.parquet
8d58a7be7876cfcd686fe9308e5a18aface3b2d878a8ba90b3e2ca1824f63724  data/coinm_1h/SOLUSD_250627.parquet
2e3cb210aadfb57e6b076e8665987528827f66efe16c7e40d0335fe9388d778d  data/coinm_1h/SOLUSD_250926.parquet
d7dde08df5aff2690c56cce02cff67949eaf9492dc98821c43d5d32644c42aaa  data/coinm_1h/SOLUSD_251226.parquet
027b22b7fc22487cd0085ef019736470179389be074b7fcdc4d0575a54d8aed4  data/coinm_1h/SOLUSD_260327.parquet
feb692966aa5a69628a17d6766b84d25a619e389eba823299183887c8e52bc51  data/coinm_1h/SOLUSD_260626.parquet
3ac45aaab60c08e86d52c648b5c4d76d12a13550749623f2c7ca59a718749166  data/coinm_1h/SOLUSD_260925.parquet
5383227baeb1f584e9c8ace312dd887e5bada6f60ef20e4115de3aa083d8e7d9  data/coinm_1h/SOLUSD_261225.parquet
efc11b3e3258269d5c8bd2ba03dd81dea3ac820139af32b51c539903c72d5e0c  data/coinm_1h/ADAUSD_210326.parquet
6c4203f18135e71c47c7fcde9bc4df3ba8dcab0dbc46c28cf506b31524f56087  data/coinm_1h/ADAUSD_210625.parquet
57c9ef20d4c7424be0f4f70672fa120cf7792f523910344b8e07c03255481758  data/coinm_1h/ADAUSD_210924.parquet
c6fe00fc7d8fd9f56e37198cce8a4f0f7c7e4b8da4b9eca6bbc2520ee930e254  data/coinm_1h/ADAUSD_211231.parquet
bf6f7e0bad132e639554cfd2e7352133d068b2900505cdccce941240ea7bb314  data/coinm_1h/ADAUSD_220325.parquet
7271bc8d6c78c3636c35d1f0e894d2377db68dc534dfc493a50d9f4c3655f5fa  data/coinm_1h/ADAUSD_220624.parquet
f24da4963c33e1f298f8dd76e7f4749dbfb97ccf6ad89d5ae21c3ef275bf874e  data/coinm_1h/ADAUSD_220930.parquet
d3f4392ba090e156d97fd5dba0db3a71065a237cf99682eb0cd8451367aaf073  data/coinm_1h/ADAUSD_221230.parquet
ac7d939135c3ea47e281289d1ecb08e16a06e20caf7dbc4fe7c9bf328039c2a2  data/coinm_1h/ADAUSD_230331.parquet
6bfccda4592decfebbe5b23b5f58b76ecd7d0892e0839133170789410edb56b6  data/coinm_1h/ADAUSD_230630.parquet
47e922b73085992e0d484f1bb2c7e76b3d6414f5cb83c9141fbf5d7a5b05f95e  data/coinm_1h/ADAUSD_230929.parquet
c398408f76bb891ced6dd9fb60ef1975fa2466ca35bb1e99b49324d2f486f233  data/coinm_1h/ADAUSD_231229.parquet
64466efa19bee1d9386b39d44f3e67670114768be4b423f182ff298bdb817684  data/coinm_1h/ADAUSD_240329.parquet
fa7f4ef246243401882a0450a3e6e59a543712818f128f32fb4fe97510c5f276  data/coinm_1h/ADAUSD_240628.parquet
632164c6453629bb15ea1af6a56db75c8f52e78ae14528dfc5052d26d44ecdd4  data/coinm_1h/ADAUSD_240927.parquet
9acda865ef70f90b9e9cb19099db925b3e750983501fb667f8b8100d99c5f04f  data/coinm_1h/ADAUSD_241227.parquet
81cf3fe4073821c7a95a45677117726d8edcdeffd7ea7fe279ce7dfd4fb62569  data/coinm_1h/ADAUSD_250328.parquet
536e87fb35832936e193a0f401673bb21371f0a9ba4999a3f0f87ffda4a72a0f  data/coinm_1h/ADAUSD_250627.parquet
77c33179d2a5575a7f1fa4e1211aaea0444fe953d72b8e3bf3f0551e35181367  data/coinm_1h/ADAUSD_250926.parquet
4d88145af740e3879c22ba7bdd06ba28710d0ba82eae3491fa906bebfe049fd4  data/coinm_1h/LINKUSD_210326.parquet
65f7e82c279717e8d5c2b947552508a0726f02a70d1360f818d49108d6764655  data/coinm_1h/LINKUSD_210625.parquet
b2917b9a38293f7d3e969d58f87a6da92304007bff76bb15cc2595900e2d3d18  data/coinm_1h/LINKUSD_210924.parquet
97fd0a6e3fdd6db703873b6b83f7af6548c24602551614a5f02b217dc1211932  data/coinm_1h/LINKUSD_211231.parquet
f0e0dfdcbf6be78e312f9d3d2e8adb8dedf0e383c4ef91ab7682d308e722c7b2  data/coinm_1h/LINKUSD_220325.parquet
97d7106e1b56e3047cbb0c1d97bfa00607b02405fcdd0c0281eb1e4169015264  data/coinm_1h/LINKUSD_220624.parquet
a21cca9f3128ac24155f3b7689e30d0af5613a7b24e88f1eb3f823055916c0a2  data/coinm_1h/LINKUSD_220930.parquet
cc63486dcae4a5776abda833f686d21101c1c1f7487b4817e2eab9dee4e61455  data/coinm_1h/LINKUSD_221230.parquet
98c2b62534143bde62598da8b17f6cd067edd7396276252c68597bebb3d44b26  data/coinm_1h/LINKUSD_230331.parquet
ad990e27676a8f6348f92acfdf016fa6ae01b0b362ad6acf86190c890700cccf  data/coinm_1h/LINKUSD_230630.parquet
648590719955e1e92589003e1d11306db7d55678eca6871c90ac794afb1f875d  data/coinm_1h/LINKUSD_230929.parquet
fc9235bb64eb03756aed141a41bb1620fb1de581b4c20f95c8b396dbf43727fc  data/coinm_1h/LINKUSD_231229.parquet
49d291f5820c5434c53aed6fbd96442b78c32de2db2de58a4b90e318232f5f02  data/coinm_1h/LINKUSD_240329.parquet
03dcdd519cf6482150cf416664e7216dec14e79f8790107d697d17d499acec73  data/coinm_1h/LINKUSD_240628.parquet
2dc3e659e354744a83d20c3c90b64f69f7f1235de756d6c0ac01aa950108705e  data/coinm_1h/LINKUSD_240927.parquet
9f829953dd581312112d0a151224278c6c69e02f2a6a8f4bd61a182b34e26b0a  data/coinm_1h/LINKUSD_241227.parquet
04615b760b156fa8dc9ffaa1da8f694d0770097ff4cf0c958a097acf66ff384d  data/coinm_1h/LINKUSD_250328.parquet
62de809ddf33a606b3fee97b99aa66a164331a4297491f3231d9c34d07279a70  data/coinm_1h/LINKUSD_250627.parquet
3dce85e3879eafb1214d60d6d2b7369cb2e725816231bdfe50538f7dfcf66653  data/coinm_1h/LINKUSD_250926.parquet
2cf9972284484066d22830e253dedfea4ec7c8251f005ab8c34f2bd7894d8577  data/coinm_1h/LTCUSD_210326.parquet
e4bc5b76629c5d151adf68a349211642ffe9f6e2f2f5f3e57c8fd00794e0ebf0  data/coinm_1h/LTCUSD_210625.parquet
8d327c11c176d5e149ee1f017f336705743153541bd40911998ac995696e87d3  data/coinm_1h/LTCUSD_210924.parquet
dd333ffa8feeee5e7b9558a251f924ea6b49a4650cfe1013b7f400d3d5ee00fc  data/coinm_1h/LTCUSD_211231.parquet
a9ce1ffb3fe9393ff8e461065ad3d1cb79bf0a7bb68aaca16bacc04ad31f497e  data/coinm_1h/LTCUSD_220325.parquet
5352fe9e16c6a9e4f87910ed7c69d115db83c1925d757af3c390eff3934a917e  data/coinm_1h/LTCUSD_220624.parquet
8bef764fb28f59fe83b0abd7e30910d27507fac457eb74a5e57a7ea6651cd85b  data/coinm_1h/LTCUSD_220930.parquet
d182bdf4e7cecf351b5cc8203eccaeb2bf353e9642e5e48a3694fac75525254b  data/coinm_1h/LTCUSD_221230.parquet
51a5fbf89139b4c775839db5d2de20210b1f5ed20bd55672063dde57e1ad682a  data/coinm_1h/LTCUSD_230331.parquet
8745c96fd92613236b9e1934908b503e50c9a1d015d3b66e63210a6383f2a147  data/coinm_1h/LTCUSD_230630.parquet
a927e185c0302eb74bf42c15b28f86bf11833ed2cfea7f8f6873ccb667a05659  data/coinm_1h/LTCUSD_230929.parquet
09cb79984749fb9cfc7a3d7bee68a46785c5e129a99aef1c72bf149347c86511  data/coinm_1h/LTCUSD_231229.parquet
534864b32be2ed3e06e049aa1f213965c0e2849314cb85fcb95dda07bb469d82  data/coinm_1h/LTCUSD_240329.parquet
d8d896b1602c4ce41084c55c90535dbbbc98b9bebe1ce541c898e2c3739fb292  data/coinm_1h/LTCUSD_240628.parquet
f30d3e555c7f1ceea7e5959f6f1f4031ffe66f06fed05b73b264758b2422c2ca  data/coinm_1h/LTCUSD_240927.parquet
90894342848d8c77bf3fd38202c33942a3512af488442d4b2df7ab3ba1abc108  data/coinm_1h/LTCUSD_241227.parquet
fb67120c22516c5fdb80c5c4b5770d97e20aaac00dc3c489697a9dd7d5e6aa14  data/coinm_1h/LTCUSD_250328.parquet
a5e1f771f8db75f2fe4fe4f8b460dca0d428433e4c7d849ea869a3e946309846  data/coinm_1h/LTCUSD_250627.parquet
181b01724c01f83a36164b9ff68d1f4b33bae8a4a5f212a303e34d63ed87784c  data/coinm_1h/LTCUSD_250926.parquet
d2ca795e56e1d7f7ce670c62376b5167f0bf84f7aa3cd0c21b0586a052280ce3  data/coinm_1h/DOTUSD_210326.parquet
a69097fa42d63241c417b090e254ab798c46644e43645f09c5867fe77fb297f7  data/coinm_1h/DOTUSD_210625.parquet
e208ac72f03b3e838d47ee43e8677190e04bb9d2d2c0ddfe7a2e2a2d1582d870  data/coinm_1h/DOTUSD_210924.parquet
056ed5d432fd5aaf8a37aca0f4c9303d00c0e38e93b7ce9f4a36a059e018d93f  data/coinm_1h/DOTUSD_211231.parquet
d7d6b7e28f7e9951200b64847dd624421f180d2b02dfefc59dd471b99ab6c962  data/coinm_1h/DOTUSD_220325.parquet
d57ed631e96449eadd641ab01b8ecf7830b6dc895e3f254dae9ff4210dddee74  data/coinm_1h/DOTUSD_220624.parquet
498ca6c451e14ba54a2fa67cdb58ce8bf74c45e954fd37029a16435d328f0fdf  data/coinm_1h/DOTUSD_220930.parquet
0713649b1dce13eedcc16ca0559a84295c1e06a564bb02d970a941d74b444c71  data/coinm_1h/DOTUSD_221230.parquet
9145c64fc9b922ad7c39dbc3e7851e797877879a68ce55d8ea25bda9826299b7  data/coinm_1h/DOTUSD_230331.parquet
db2dda50c8d5e292c6a4e83826ada1102bd6f07bc323fe8d5de9c2828000f1a9  data/coinm_1h/DOTUSD_230630.parquet
6f646c4401f7f94fb5373f0e11d7853b4c07ca76c8492892cda0814f211b74f4  data/coinm_1h/DOTUSD_230929.parquet
e0444c2e07e6154332ec45d2c963dc3c78f47e471eec5cc9c95422f249881528  data/coinm_1h/DOTUSD_231229.parquet
92c78a8c4332b98f50591dfb751ec75deedf454684982391bbe09b6e5ec3f0d4  data/coinm_1h/DOTUSD_240329.parquet
8bee32f566bc54aafc471f21cae5d83bcf47e406f706e142dcab83b905b6f4ac  data/coinm_1h/DOTUSD_240628.parquet
dd0850bce92c3eba44676748cdc267848956ac82d91cc42dc7eb419a478780f2  data/coinm_1h/DOTUSD_240927.parquet
a876acfc078d002e60351139bfe8d839614b47d4ab3f6c971f9a925e84a63aa6  data/coinm_1h/DOTUSD_241227.parquet
589820b40cc6f91bb347f069335e786ec40476d0aa4516f0304e4c6b011204cb  data/coinm_1h/DOTUSD_250328.parquet
6d119d5da9071c997fd3325a2552e4f3a7c29deba885020ddafbecef6b4c1cd5  data/coinm_1h/DOTUSD_250627.parquet
c3ed90c5e2ab3af7365e2008b8ebc0af9ee4a4acbad3a5fa0e07dd799bbc8a4d  data/coinm_1h/DOTUSD_250926.parquet
34c5d19593eb5529a3cdf1889e0598fbbe525c2eb9e1c75435de2f0100b4c7e3  data/coinm_1h/BCHUSD_210326.parquet
bd2c778870f85798f5387b7539b56e83f0254b7ca502e1daf26d6b5d1a7044af  data/coinm_1h/BCHUSD_210625.parquet
60e0d94fa2ad911a4811ff2cf85499f052741a7d40604f1b8b651b09d68a8702  data/coinm_1h/BCHUSD_210924.parquet
edaca19c79d4537cc0001bff6e3604d50a25f9bddeefd064a8710ce23ea4ee35  data/coinm_1h/BCHUSD_211231.parquet
67dcccbad5dde24447b813a14081ce9274efeade66af69dfc1191cc1f2e71c6a  data/coinm_1h/BCHUSD_220325.parquet
2e2051477f513275bbacbb228048dad91feb63ebd24f37bcbd5439094cf1219f  data/coinm_1h/BCHUSD_220624.parquet
a5b0ab7f2cb1e4c96b067a98963e076b5d503bc341bede46cb7e635f80d83832  data/coinm_1h/BCHUSD_220930.parquet
37af53aed6b26e0c0b0e111da0d7776118c528c88afe7c20e4b569d1eed1cde9  data/coinm_1h/BCHUSD_221230.parquet
a96c9315bd25273beb35a40748e4eccba4cc51dbbf104ad4732964d754dd50e5  data/coinm_1h/BCHUSD_230331.parquet
a006cfd83845a6ed0fdf64d0a1109478459af97f12d7dccaad12e2c5eb8598fa  data/coinm_1h/BCHUSD_230630.parquet
3d60b5b7b59ef97c7d32d2517b6c27d62b61b07b3c4ee5abe74837abdc95dab5  data/coinm_1h/BCHUSD_230929.parquet
a50b7d6361b4f7ba5e5b5c1b53d743c81c55c80734f7a188156af8715a922cb4  data/coinm_1h/BCHUSD_231229.parquet
0665006ff5db8ab54e7a9fd81104e33fcc1066fecf1d6c7b5b44476446ed5df8  data/coinm_1h/BCHUSD_240329.parquet
0d16766a05141932d949c4f7f54a5e51e1b87079fd13449e5df09c46891cf9d3  data/coinm_1h/BCHUSD_240628.parquet
85b65efe4b2e3c39843eb09d585750614b2b884e31b93af897ce131d13df2399  data/coinm_1h/BCHUSD_240927.parquet
7f7d26d29ee3e8a759642d763bf5c10ac6d33ec01fdf0dd4cc533e432c7a6e1c  data/coinm_1h/BCHUSD_241227.parquet
a9efe90a7f055050bb43ab387d30075c9e1b41df4d8fc71182b7082e3ac48ede  data/coinm_1h/BCHUSD_250328.parquet
6cf09ba440cffa0b8cf2f8bf4773d824f07c22104cb220c7872787c07c8cb3ef  data/coinm_1h/BCHUSD_250627.parquet
abb1e4abf69e5290ea56ac2a8430d4506e65f9a5c02af66568938d083e58a7cf  data/coinm_1h/BCHUSD_250926.parquet
30a86125842d7aabd24943788b79c522fe9e1c3cb4126f5c99a2578147bef7b3  data/spot_1h/BNBUSDT.parquet
93308aa30285edc7b83def4aae143424602497a262e93d5aa6745c864e76c619  data/spot_1h/XRPUSDT.parquet
e1d773011a8bf6e5e4d43414caa115f8d51e687dccf98182e0b349f9b6944b61  data/spot_1h/SOLUSDT.parquet
ef6ef20361a043a0823777b95bf0a27c33c41e4bdae30cceb84e8106e2d5334d  data/spot_1h/ADAUSDT.parquet
d484f25c10bbb7e8da6ce1cadbbec2436bb601c7c6e90b9ba8d5649c17d9e997  data/spot_1h/LINKUSDT.parquet
c63122f39fd340367357aaa36e40a049d77b557531f14cb79219980d35a62965  data/spot_1h/LTCUSDT.parquet
c3f6c1654a6e9a255a4d3f16cc4f9d2e858c22701e9fffe5cc4f11a4c7e15568  data/spot_1h/DOTUSDT.parquet
1cefb0c019f5d6ca0b88c431bf06e74c43e458d541569d760606c26561945356  data/spot_1h/BCHUSDT.parquet
8ade5bc2d638d4bf784781b662f5de31496c671d810653ea6888065e5d27f8b9  data/macro/ust_3m.parquet
32753f108addabfc193580db81da783324254c3d06dea907b7b7bf75d3194cbf  docs/provenance/coinm_1h.json
a1a25977798204f913f900bb5f28ea1d6cf244347e655ec4802d687999ecbeb8  docs/provenance/spot_1h.json
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba  scripts/run_clockflow.py
760bd29c4f22c9f8d6a78e3cb137baebd7f0b97f3f7ac7bada1eacfd7ddb240b  scripts/run_locked_carry.py
796d9af42e9d0b1ce757cdca50a9f928306f5097bf25e0b87908f5d04169d8bb  scripts/run_locked_carry_alts.py
c450dd3aac0b475f724beb3e110e7345ed7b4d4c148e099fb2f04e92f3b1bf6b  tests/test_locked_carry.py
007e6de6737a84262e43f1ac92a8b545f8b82c5a43dd7cdc899b0dc0187256c7  tests/test_locked_carry_alts.py
```
