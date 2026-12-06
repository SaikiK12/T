# PREREG: bitstamp_px_v1 (R550), R549's funding-gap trade WITH price legs

Freeze with `lab.prereg.freeze()` before the real run. After that this file is never edited; a changed idea is a new
lane. **This file is not frozen in the authoring session: no `PREREG.sha256` is created, no real-data statistic is
computed, and the only execution is `--selftest`, the unit tests on synthetic fixtures under `/tmp` and
`--print-inputs` (hashes only).** The price fetch has been run by the owner since the first draft; the inputs block below
lists the price manifest and the 26 price CSVs with the hashes that `--print-inputs` printed after the last edit of the
runner (see "Freeze procedure"). **Revision before the freeze:** the rule for a missing price leg was changed from "zero
price leg, funding kept" to "earns nothing" (see "Features, formulas and rules"); the old rule is reported only.

- **Registry id:** R550
- **Method id:** M574
- **Owner (single writer):** the session that freezes it
- **Date registered (UTC):** 2026-12-06
- **Parent lane:** R549 `bitstamp_gap_v1` (method M573), funding only. This lane changes one thing: it adds the price legs.
- **Code:** `scripts/run_bitstamp_px.py` (selftest: `--selftest`), `scripts/fetch_bitstamp_hl_prices.py` (acquisition).
  The signal and cost engine is `scripts/run_bitstamp_gap.py`, hash-pinned by R549. This runner does not edit it. It
  executes the exact bytes that the inputs block pins and just verified, so the engine cannot differ from R549's.
- **Trials:** 1. One decision cell: the equal-slot portfolio at 2x cost over the primary window, funding plus price legs.
  Per-coin rows, the funding-only and price-only components, the with/without mismatch variants, the capital bases and
  every other number below are reported, not tested.
- **Mode:** mechanism screen, not a trading verdict.

## Question

R549 found that the daily funding gap `G_d = H_d - B_d` between Hyperliquid and the Bitstamp-by-Robinhood perpetuals,
traded with R275's trailing sign rule on funding only, covers a flat 6.5 bp per unit of position change (R549 funding-only
result as seen by the requester: DATA_PASS, 2x net 8.35 %/yr on one-leg notional). Does the same trade still pay at 2x cost
once the price P&L of the two legs is included, or do the price legs give the gap back (R525's finding for the floorless
x floor pairs: price legs lose the gap, slope -1.06 to -1.25 on entry-price-gap convergence)?

**Not measured, and stated plainly:** no fill model, no intraday path, no margin call or liquidation, no borrow, no
transfer or withdrawal cost, no capacity beyond a descriptive volume line, and **no cost for rebalancing the two legs back to
equal notional each day and no drift of the two notionals** (the price leg below uses equal one-leg notional on each leg at the
start of every day, which is optimistic for a position held for weeks). The **Bitstamp funding formula and unit are still
unverified** (bitstamp_verify.md section 1.4). A DATA_PASS says the published funding plus daily-close prices would cover the
flat costs under this rule. It does not say any money can be earned.

## What the author had seen / seen exclusions

- **The R549 results were seen (funding only), by the requester and the owner:** the funding-only portfolio passed at 2x
  with about 8.35 %/yr on one-leg notional. The author of this PREREG has read no number from
  `experiments/bitstamp_gap_v1/results/` (only file names), and no price value from either venue.
- **2026-12-01 through 2026-12-06 are already looked at and are excluded.** No funding or price value for an axis day on or
  after 2026-12-01 enters any statistic. The bar that OPENED on 2026-11-30 closes on 2026-12-01 00:00, so it is the price at
  axis day 2026-12-01; the fetch stores it (window as requested) and the runner never reads it.
- R525's price-leg result is prior knowledge used for the forecast. It concerned other venue pairs and entry-price-gap
  convergence, not Bitstamp, so it is a prior and not a measurement of this lane.
- **The missing-price rule was changed after the first draft because of a coverage finding that the requester reported from the
  R549 round:** the Bitstamp ENA series has 4 daily bars in the 360-day window with 100% zero funding prints, and ADA, AVAX, LINK, HYPE,
  TAO and ASTER have missing days. This is a bar-count finding. The author of the change read no price level, return or other
  price statistic, only the sha256 values printed by `--print-inputs`.
- No real-data statistic was computed while authoring. File schemas, row counts, sha256 values and
  `scripts/base_rates.py --family carry --power 0.5` (a registry read) were the only real reads.

## Data (read only)

- **Funding, read in place from R549's pinned files (nothing copied, nothing written):**
  `data/bitstamp_perps/funding/<coin>usd-perp.csv` (24 contracts and `manifest.json`, recorded by
  `scripts/record_bitstamp_perps.py`) and `data/bitstamp_gap/hl_funding/<COIN>.csv` and `manifest.json` (R549's fetch).
  The hashes below are R549's, unchanged (checked against the R549 PREREG block: all 43 R549 lines match the files now).
- **Prices, to be fetched by the owner into `data/bitstamp_px/`** by `scripts/fetch_bitstamp_hl_prices.py`. Public, keyless,
  paced at one request per second, generic client name, bars opened in `[2025-11-15T00:00Z, 2026-12-01T00:00Z)`.
  - Bitstamp: `GET https://www.bitstamp.net/api/v2/ohlc/<coin>usd-perp/?step=86400&limit=1000&end=<unix>`, paged backwards
    (`limit` at most 1000). Fields `timestamp` (UTC bar OPEN), `open`, `high`, `low`, `close`, `volume` (base units).
  - Hyperliquid: `POST https://api.hyperliquid.xyz/info {"type":"candleSnapshot","req":{"coin","interval":"1d","startTime","endTime"}}`.
  - Output `bitstamp/<COIN>.csv` and `hyperliquid/<COIN>.csv` (columns `time_unix,open,high,low,close,volume,notional`, with
    `notional = close * volume`, volume being in base units), `receipts.jsonl` (opened with mode `x`) and `manifest.json`
    (rows, first and last bar, sha256, bars dropped as still forming, missing days, coins without history, failures).
  - Still-forming candles are dropped (a bar is kept only when open + 86400 s is not after the fetch time). The fetch
    refuses to run when the manifest, receipts or any CSV exists, refuses an `--end` in the future, exits 1 on any failure and
    leaves no CSV for a failed series.
  - The Bitstamp response shape (`{"data": {"ohlc": [...]}}`, string values) is from the public documentation and examples
    and was not checked against the live endpoint in the authoring session; the fetch fails closed on any other shape.
- **Coins (13, mapped by name):** BTC ETH SOL XRP DOGE SUI ADA AVAX LINK ENA HYPE TAO ASTER. The coins used are those R549's
  engine uses (a Hyperliquid funding CSV is pinned). **Every used coin must have both price series in the price manifest**
  or the run stops with nothing written. A day without a bar on either venue is a missing price (below), and its coin-day
  earns nothing.
- **Staleness and look-ahead:** all values are latest-vintage files. The signal at axis day d uses funding up to d-1 only, and
  the price leg of day d uses prices at 00:00 of d-1 and of d.

### Frozen inputs

The runner hashes every line below against the exact bytes it then parses (including the R549 engine and `lab/stats.py`,
which it executes from those bytes), refuses a symlink or a path leaving the repository, requires every file it reads to be
listed (all 13 Bitstamp funding CSVs, both funding manifests, the price manifest and both price CSVs of each used coin), and
repeats the whole verification after the measurement. The real run has no `--data` or `--out` option.

```inputs
5b47345d6d9311a0bfef60de7015b03bfc5aaf872aee5a422861c30c39cae9b6  scripts/fetch_hl_funding_bitstamp.py
2139cd6504941c34162ca34ff1d3c698c5eb84385b9adc65aa430ed480309416  scripts/run_bitstamp_gap.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34  lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
0645601daa8abf0a8285c7dea703b3fa557f247f1c84c48f82a9c6b8e6f6b7d8  data/bitstamp_perps/manifest.json
10e7c0b0959b0a33987ca9008fc44d6c89ca4577850f2b564d174958ea5aa7e8  data/bitstamp_gap/hl_funding/manifest.json
2786d05e28a8e7e24f77222a6ece3b245db3d9f2335f42bde7a827a17d2ba6bb  scripts/fetch_bitstamp_hl_prices.py
e9a7be83b6b7897fa9d32b9d17a78334790acbf17b8cc3f591e22df51a31686f  scripts/run_bitstamp_px.py
d5adb5eabc8acdf02a697ff54841f9734ea3affd7041193063a700653920e9e5  data/bitstamp_px/manifest.json
f447d064dadf90a51170a7da3422392c4fdd88a82263af4aeaa02d4c0cd98884  data/bitstamp_perps/funding/adausd-perp.csv
2a29bd6545f8f326d99803b59b2f20095cae322b2e12c6ad02715dc13c22d77c  data/bitstamp_perps/funding/asterusd-perp.csv
6fde14c5bbaf225d4a49bb1a2664294b00df45c2121af52366cd17e22476c490  data/bitstamp_perps/funding/avaxusd-perp.csv
f3e52c8bb1733fe89614d5f5425b7b6a77b4dd0395c8678957fcdf94ac90ed8c  data/bitstamp_perps/funding/brentusd-perp.csv
e5b569e74859b14b7721ea5337f1180f856a929ac3bae27606be22c9f2eb4add  data/bitstamp_perps/funding/btcusd-perp.csv
ab08913b07c4f2e59a78b43e81e68ed1f871b78c6323429cf32d96ee951cf418  data/bitstamp_perps/funding/dogeusd-perp.csv
383ba05e7373f394787ea911e9821c7af2f7ea4388828387ee50196ccda9a580  data/bitstamp_perps/funding/enausd-perp.csv
b3f5e49279025621d5e3d28912633dbd3838d904310a1d00722495b39b62e531  data/bitstamp_perps/funding/ethusd-perp.csv
127d2cedc4ebef3d9f6cf0138672539ac890e0236cc70373f3c58441fc5ae29b  data/bitstamp_perps/funding/eurusd-perp.csv
67abb3b56223c92aa6ad2e560fd91581597c3bc6f61376c4d393f67b8e983ffc  data/bitstamp_perps/funding/ewyusd-perp.csv
201f2e5e8469a12c2fe1e4b3563b5e8870df829de5520348518ee68eb50eee6a  data/bitstamp_perps/funding/goldusd-perp.csv
6bc00bf5388bf5bf6580c246bb57f057778076fcf2eeb098f54a2fc877a70521  data/bitstamp_perps/funding/hypeusd-perp.csv
d65be17767257d490d1e24bbe0f427c31a0a75b486d0358699a7185aabfa0037  data/bitstamp_perps/funding/linkusd-perp.csv
da9fd593a26297e0a803155486799785e787dd9e2c24f801abd4e2108d927d9b  data/bitstamp_perps/funding/litusd-perp.csv
9ed8277d8318eb1aba2aa074b9d6bfd17a743687dfdc7adaa99a785a67a9a652  data/bitstamp_perps/funding/nearusd-perp.csv
b94c30317386bec2118497829d224f34eb359ea6959794a08219bda8ad32129e  data/bitstamp_perps/funding/paxgusd-perp.csv
23ebc3c49be8fc1e72ebf8b2948607e1a055a17c401cc365513156ac1ea6649f  data/bitstamp_perps/funding/qqqusd-perp.csv
393ce1bd2668d9846f8e8c27b64d89f6a04cf100f59ed5710880f06b8c47abf6  data/bitstamp_perps/funding/silverusd-perp.csv
728c0a600f8e64ff1c1f7b1e23683c4b4aaca540dfaac4721b0b310657779061  data/bitstamp_perps/funding/solusd-perp.csv
ea4ef05a79f65422046a928bbc9bb40a01f34bcf1d032625a0af9dc3a19261f4  data/bitstamp_perps/funding/suiusd-perp.csv
d361e7276cc3bb691da47ba5c0d89f33e402dda06dde126e518839d4754ab439  data/bitstamp_perps/funding/taousd-perp.csv
6fbe5df643711a849a0c70bcd54bbca9f6727ea4c6e1bece2b68003ec0b02055  data/bitstamp_perps/funding/wtiusd-perp.csv
213952a3fcc98da43258d2bf51b851120fdc5295be4102d860e4e2a4df02c06c  data/bitstamp_perps/funding/xrpusd-perp.csv
1f589fddd5865c20d8ef7440ed3cee599805802089efa96f6f02b00f65c910b4  data/bitstamp_perps/funding/zecusd-perp.csv
104648159e6ed2f24025277f2fa818b055cbc2b928816d1b37d7b0e01878ed6e  data/bitstamp_gap/hl_funding/ADA.csv
c00929a8182a11beeb088f33c66e615f1ad44d95dab585bcb0260e779c8adc84  data/bitstamp_gap/hl_funding/ASTER.csv
aba4e0fe63f13d0952ef68fdf7671eb711e984bf86d4ca04ccf3e7e2951fd634  data/bitstamp_gap/hl_funding/AVAX.csv
2adfb6e77d6561a9bfc34a2c01f7586fea7cbad5c51c1c0cb03b89ae736e808f  data/bitstamp_gap/hl_funding/BTC.csv
6cdbc3e17a0d416eca2c7fc01629d10b88e41818933c94a8304f79bfcd8ae8ed  data/bitstamp_gap/hl_funding/DOGE.csv
ace0fef949679ac7e0d1479779c331df4f71d4d52b3d0d8172692d555cbda867  data/bitstamp_gap/hl_funding/ENA.csv
6155449515ebca80bf46dd7991c9f512762cd9f7fa3a0444c826133862dc1bdd  data/bitstamp_gap/hl_funding/ETH.csv
549aa28802eb0d788fc11d99d7f8e67d4c7c709d720cb1b6f8050964dc580e4c  data/bitstamp_gap/hl_funding/HYPE.csv
b165a59cc5a80e06aedbb89805e0730c676d10499a2269c01c3d2a58cb5778d8  data/bitstamp_gap/hl_funding/LINK.csv
a9a2ff4e4f483f00c732eae082291f1e2004bd0bcdf76d60db2a2a1ea4374e73  data/bitstamp_gap/hl_funding/SOL.csv
9636a516bd94cf57f8a85e8da7d41e168c945693a1509be091b47e88e083b2cb  data/bitstamp_gap/hl_funding/SUI.csv
5275ab4eeeead008fedb946e9b33b16428b206d67c699e75b30b82af29b480bd  data/bitstamp_gap/hl_funding/TAO.csv
8dbf6db6194de77f88acf50f40600bc4204c24fca764b4b4cd2c71b77a0ce053  data/bitstamp_gap/hl_funding/XRP.csv
805e5d4d407810b8daa6f3768cee5fec99d731e48a1a5311d0733650f5b67d34  data/bitstamp_px/bitstamp/ADA.csv
bb350c70c8b1ccd3f0893b43a039e153274a83e898e61b2f891646cbfa22e189  data/bitstamp_px/bitstamp/ASTER.csv
edfb34417467b10710d1724f8d5a0bef99fc01d331c60ef2ebe7bd27cfdb70e1  data/bitstamp_px/bitstamp/AVAX.csv
33042d2cbcde34ce4118d5ab20f34cb8d5f9a1c1bbdcce2f5d8843060ca36d58  data/bitstamp_px/bitstamp/BTC.csv
e7944f4321f868a23bdea6f941698d3d2345cc13a20ea6b63efd9d5411417dc1  data/bitstamp_px/bitstamp/DOGE.csv
30be1d429c7ebd357972c71b0d56bfa39ee513d44b48e98ae4721df2ac030356  data/bitstamp_px/bitstamp/ENA.csv
a6243c8307268ad4370297778bc81e222517783a4e638893c0c036f29144cc4a  data/bitstamp_px/bitstamp/ETH.csv
07e704e68307470b9a2591dde0fd89f8f4e345ede0a6f5101779a6f5697bb01b  data/bitstamp_px/bitstamp/HYPE.csv
e88537ee4a8ca27a21117ff6bffc026d5571c01cd1890bf308a7a28f0a4a8c59  data/bitstamp_px/bitstamp/LINK.csv
784f5beb5ed8a0604c60da7e6d5fb9eca947785af0b4d7a1f49ead99a0364cce  data/bitstamp_px/bitstamp/SOL.csv
fcf25e070a48c737e4bb50494a5ee957ae9a05a33c6a1a8d1ddb2e00134e19b3  data/bitstamp_px/bitstamp/SUI.csv
ad4e97ac774689f2566b6ba5266bc2d3b98a85bd4d977d35052bc22e780ecf2a  data/bitstamp_px/bitstamp/TAO.csv
b04a1f602ad4d9dfc140ac7b44a5de02423048dee333fc0ef78e5fc2d1c0a548  data/bitstamp_px/bitstamp/XRP.csv
61e1e646e6197587ec179fe4a7de60bb3db31e504f9c311374cf70ec2889c804  data/bitstamp_px/hyperliquid/ADA.csv
ad6ed1f947b4667a6dc48e27ef279e14c313618d95c1d2c912f360ab0f69e1bc  data/bitstamp_px/hyperliquid/ASTER.csv
6a7d2e3437bde6693701898fbfd523f876e042b25d39854c793917dd1400d263  data/bitstamp_px/hyperliquid/AVAX.csv
76299ada8c5df50e7b7c847b17f74be9af2fa45adad6a48ae1441fa8283af80a  data/bitstamp_px/hyperliquid/BTC.csv
cd1b20a0fd853d4f1c30e0d8cd0cf965b2406da938c27f74b2b90172a9f1ff3a  data/bitstamp_px/hyperliquid/DOGE.csv
81b95a14239995077f8c54f285bd33e6df22d6289fa6742213bb672731ce2ae0  data/bitstamp_px/hyperliquid/ENA.csv
522a58dbad2387885d82fc7005c6b647b8181ed080893fb6dc9d6850f10083c2  data/bitstamp_px/hyperliquid/ETH.csv
f2aca413bdd1880eb5ccee89a1643bc69b2c2bb7cbe12516cc113b1aeaade0eb  data/bitstamp_px/hyperliquid/HYPE.csv
5ccab7afd8547cc31190f6af11a434c788c614a9b1c5d25932591c45d1508f2a  data/bitstamp_px/hyperliquid/LINK.csv
64e15857fc0364c93f094437b6b84a85d85e9730301f628b1bf5cf14fe39a6ef  data/bitstamp_px/hyperliquid/SOL.csv
cf05fded8230198218196d426164d31a45e2834bc0d09e9714ff7446adcbaa47  data/bitstamp_px/hyperliquid/SUI.csv
49045e19933cfc1c4b29a676ac3e7d86785464b3e35081a9289c6b6266dad33c  data/bitstamp_px/hyperliquid/TAO.csv
9f72443d930efd3fccf53f6b9fb363d5802d64bd35722f271a1e713e5bf506dc  data/bitstamp_px/hyperliquid/XRP.csv
```

## Freeze procedure (owner)

1. Run `.venv/bin/python scripts/fetch_bitstamp_hl_prices.py` (real network, about 26 paced requests). The exit code must be
   0 and `manifest.json` must show no failures and no skipped coin.
2. Run `.venv/bin/python scripts/run_bitstamp_px.py --print-inputs`. Append its `data/bitstamp_px/...` lines (the manifest and
   one CSV per coin and venue) to the inputs block above. Nothing else in this file changes. Lines printed as
   `# MISSING ...` mean the file is absent and must not be pasted. If any line of the existing block now prints a different
   hash, stop: an R549 input changed and this lane is invalid.
3. `lab.prereg.freeze()` the file, register the round (R550, 1 trial, method M574), then run
   `.venv/bin/python scripts/run_bitstamp_px.py` once. The runner stops with an error until every required line is present.

## Window, day axis and prices (exact)

- **Axis:** one point per UTC day at 00:00, as in R549. Axis day d covers funding prints in (d-1, d] and the price move from
  axis day d-1 to axis day d.
- **Price at axis day d** is the **close of the daily bar that OPENED on d-1** (it closes at d 00:00 UTC), on each venue
  (`P_B(d)` Bitstamp, `P_H(d)` Hyperliquid). The first used bar opened 2025-12-03 (axis 2025-12-04); the last used bar opened
  2026-11-29 (axis 2026-11-30). A bar that does not open at 00:00 UTC, a repeated or unordered time, a non-positive close, a
  negative volume or a `notional` that is not `close * volume` stops the run.
- **Primary window (decision):** axis days **2025-12-05 .. 2026-11-30 inclusive** (361 days). Axis days 2026-12-01 and later
  are never used. There is no sample A in this lane.
- **Per-coin overlap, the signal, S_d, the slots, the weights and the costs are R549's, executed from the pinned engine:**
  `G_d = H_d - B_d`; observed day = 3 Bitstamp and 24 Hyperliquid prints on distinct hours; trailing mean of G over d-14..d-1
  with at least 10 observed days and `|mean| * 365 >= 5 %`; weight `1 / max(10, n_active)` (10 slots); 2 bp Bitstamp plus 4.5 bp
  Hyperliquid per leg-side, so 6.5 bp per unit of `|position change|` at 1x, with 2x and 3x multiples; entry on the first
  position day, liquidation on the coin's last overlap day.

## Features, formulas and rules (exact)

- **Price returns:** `r_B(d) = P_B(d)/P_B(d-1) - 1`, `r_H(d) = P_H(d)/P_H(d-1) - 1` (simple returns). The price gap return is
  `pg(d) = r_B(d) - r_H(d)`.
- **Earned per unit of position:** `S_d * G_d + S_d * pg(d)`. With `S_d = +1` (long Bitstamp, short Hyperliquid) the day earns
  `G_d + pg(d)`; with `S_d = -1` it earns `-G_d - pg(d)`.
  The two legs are taken at **equal notional, rebalanced to the same notional at the start of every day** (this ignores the
  drift of the notionals and charges no cost for that rebalancing; stated as a limitation, not modelled).
- **Missing price (PRIMARY rule):** if any of `P_B(d)`, `P_B(d-1)`, `P_H(d)`, `P_H(d-1)` is missing (a Bitstamp day with no
  bar is one), the price leg of day d is missing and the coin-day **earns nothing**: funding and price are both 0. The
  position `S_d` and the costs are unchanged (the same treatment as the "without flagged" variant below), and the coin-day is
  counted (`price_leg_missing`). One missing price removes two coin-days (day d, where it is `P(d)`, and day d+1, where it is
  `P(d-1)`). The earlier rule (price leg 0, funding still earned on the day) is **reported only** as the variant
  `keep_funding_on_missing_price` at 1x, 2x and 3x. Reason: the earlier rule earned the funding on days when the market did not
  trade, with no price risk, which is optimistic (R549 found that the Bitstamp ENA series has 4 daily bars in the 360-day
  window and only zero funding prints, and that ADA, AVAX, LINK, HYPE, TAO and ASTER have missing days).
- **Total daily earned** for coin i on day d: `S * G + S * pg` when the price leg is complete, **0** when it is missing,
  weighted by the R549 weight; cost as R549 on the weighted position change (so a dormant listing pays its entry and
  liquidation cost and earns only on its days with two consecutive bars on both venues).
- **Mark-mismatch guard:** a coin-day is **flagged** when `|P_B(d) - P_H(d)| > 0.02 * P_H(d)` at its axis day (identical to
  `|P_B/P_H - 1| > 2 %` for `P_H > 0`, written without the division so a ratio of exactly 1.02 is not flagged by float noise).
  **Flagged coin-days are not dropped from any decision number.** The report gives the share of flagged coin-days (flagged
  over coin-days with both prices, overlap days only), the number with a position and each coin's maximum `|P_B/P_H - 1|`.
  A descriptive "without" variant sets the earnings (funding and price) of a coin-day to 0 when its axis day **or the day
  before** is flagged (the price return of a day uses both endpoints); position and costs are unchanged; reported at 1x, 2x
  and 3x next to the "with" numbers.
- **Statistics (portfolio and per coin, each cost level):** annualised net = mean daily net over defined days times 365 (fraction
  of ONE-LEG notional per year); Newey-West t with `lag 20` (`lab.stats.newey_west_t(series, 20)` on the calendar-day net series,
  NaN where undefined); halves (first ceil(n/2) defined days, then the rest) annualised; top-10-day share = sum of the ten
  largest daily nets over the total net (undefined when the total is not positive or there are fewer than 10 days).

## Primary screen and decision (exact)

On the primary window, portfolio net **funding + price** (a coin-day with a missing price leg earns nothing), annualised on
one-leg notional, 2x cost:

- **DATA_PASS:** 2x net > 0 **and** Newey-West t (lag 20) >= 2 **and** both 2x halves > 0 **and** top-10-day share of the 2x net
  strictly below 0.5.
- **PARTIAL:** not DATA_PASS and 1x net > 0.
- **NULL:** otherwise. An undefined t, an undefined top-10-day share or an empty series fails the test it enters.

A DATA_PASS authorises only a verification of the Bitstamp specification and a separate lane with a fill model and an
explicit cost for rebalancing the legs. It is not a trading verdict.

## Reported, not decided

Everything below is descriptive and carries no gate. Per-coin versions are given where noted.

1. **Components (portfolio and per coin):** gross funding under the primary rule (mean daily funding earned x 365, missing-price
   coin-days at 0; `funding_gross_ann_if_kept_on_missing_price` gives the figure with that funding kept), gross price leg, cost
   drag at 1x, 2x and 3x, the funding-only net at 1x, 2x and 3x (R549's own funding-only rule, which keeps the funding of every
   observed day; the run asserts it equal to the pinned R549 engine to 1e-12; a difference stops the run), the Newey-West t (lag 20) of the price leg alone and of the funding-only net, and the price-to-
   funding ratio on position days (`sum(S*pg) / sum(S*G)`; about -1 means the price legs give the gap back).
2. **Annualisation bases (every net, every cost level):** (a) one-leg notional (the decision basis); (b) two-leg capital with
   1x margin on each leg, capital = 2 x one-leg notional, so net / 2; (c) a stake view at 2x leverage on each leg, margin =
   notional / 2 per leg, capital = one-leg notional, so net x 2 / 2 (numerically equal to (a); it is stated separately so the
   comparison is explicit and carries no buffer for margin calls). Each is also given minus the **4.13 %/yr bill** (the T-bill hurdle R275 used).
3. **Bitstamp daily notional** per coin and pooled, on overlap days in the window: the notional of the bar that closes at the axis
   day (`close * base volume`), median, 10th percentile (linear interpolation) and the share of coin-days **strictly below
   50k USD** (capacity, descriptive only).
4. **Funding gap versus price gap (the key diagnostic):** for overlap coin-days with `G` observed and a complete price leg, the
   Pearson correlation and the OLS slope of `pg(d)` on `G_d` (pooled, per coin, and the mean of the per-coin correlations), the
   same for the trailing mean of G (the signal) versus `pg(d)`, the number of position days and the annualised funding and price
   legs on them. "Price gap changes" are `pg(d)`, the day's difference of the two venues' simple returns, which is
   the change of the price-gap level up to a second-order term. This is not R525's entry-price-gap regression; it is the
   same-day relation. A slope near -1 means the price legs return the funding gap.
5. **Bootstrap:** moving-block bootstrap with **30-day** blocks of the 2x net daily series, 2000 resamples, seed 550, 5th and 95th
   percentiles of the annualised mean (a 90 % interval, one-leg basis).
6. **Day-of-week split:** number of days, 2x net, gross funding and gross price, annualised, by the weekday of the axis day.
7. **Mismatch guard** (as above), **missing price legs**, per coin and pooled, and the "without" variant. Missing price legs
   are reported as: the number of missing-price coin-days in the overlap and of those with a position (pooled and per coin), the
   annualised funding that those days would have earned if kept, and the **share of the portfolio's funding gross that came
   from days with a missing price leg** (pooled, and each coin's share of the portfolio total; ratio of sums over the window,
   undefined when the funding gross is 0).
8. **Missing-price variant `keep_funding_on_missing_price`** (portfolio, 1x, 2x and 3x, with the same statistics as the primary
   net): the earlier rule, price leg 0 and funding kept on the missing-price coin-days. Reported only, no gate. The per-coin
   rows of `coin_days.csv` carry `price_missing` and `funding_if_kept`, so the variant can be rebuilt from the file.

## Cost sensitivity

1x = 2 bp Bitstamp + 4.5 bp Hyperliquid per leg-side (13 bp per round trip); 2x = 26 bp; 3x = 39 bp. Every net, NW t, half and
top-10-day share is reported at each level for the portfolio and for each coin. The decision uses 2x; PARTIAL uses 1x. The
price legs carry no cost beyond R549's position-change charge (rebalancing costs are not modelled).

## Features lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / received / computed | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| G_d, S_d | R549 funding | Hyperliquid and Bitstamp perps, as R549 | (d-1, d]; trailing d-14..d-1 | as R549 | yes for days <= d-1 | current-survivor, same 13 coins | as R549 |
| P_B(d) | Bitstamp daily `close` | Bitstamp (Robinhood) perp `<coin>usd-perp`, USD, last-trade close | bar opened d-1, closes d 00:00 UTC | published at the bar close, fetched later | yes (position set at d-1 00:00 uses no price after d-1) | current-survivor | missing bar = missing price leg: the coin-day earns nothing (funding and price), counted, never a zero price |
| P_H(d) | Hyperliquid daily `c` | Hyperliquid perp `<COIN>`, USD | same | same | yes | current-survivor | same |
| pg(d) | P_B, P_H | difference of two simple returns | d-1 to d | computed | n/a (result) | inherits both | missing for the day when any of four prices is missing; the coin-day then earns nothing (funding and price) |
| flag(d) | P_B, P_H | abs price difference over P_H | axis day d | computed | n/a (diagnostic) | inherits both | not dropped from decision numbers |
| notional(d) | close, base volume | Bitstamp, USD | bar opened d-1 | computed | n/a (diagnostic) | inherits | missing bar = missing |

The signal for day d is fixed at axis day d-1 00:00 (the last funding print in its window), the same instant at which the
price leg of day d starts. The daily-close prices are assumed to be tradable at 00:00 UTC; no latency or slippage beyond the
flat charge is modelled. Both inputs are latest-vintage and current-survivor-only; the lane makes no cross-sectional claim.

## Forecast (outside view, written before the freeze)

**P(DATA_PASS) = 0.14.** No price statistic of any kind had been computed when this was written. (First draft 0.16; lowered to
0.14 when the missing-price rule changed, see the power line below.)

- **Family base rate:** `scripts/base_rates.py --family carry --power 0.5` (read 2026-12-06) gives a carry pass rate of 0.55 over
  29 decided rounds, Laplace-implied prior 1.00. That overstates the prior here: the carry passes are funding-only or
  engine-consistent cells, and R525 found that for venue pairs the price legs give the gap back.
- **Prior that the effect is real (pi) = 0.25** (the requester's suggestion, adopted). It requires that the funding gap of R549
  (8.35 %/yr funding-only at 2x on one-leg notional) is not offset by price-gap moves. R525's slope of -1.06 to -1.25 on
  entry-price-gap convergence says the price legs on other pairs lost about as much as, or more than, the gap paid. If the same
  holds here the price leg is about -8 to -10 %/yr on one-leg notional and the 2x net is about zero or negative, which fails.
  The 0.25 allows that a thin, Robinhood-fronted Bitstamp market with stale last-trade closes behaves differently, and that the
  funding gap here is a floor-versus-no-floor artefact (R533) that is not a premium to be converged.
- **Power at the decided look = 0.52** (0.6 in the first draft, which was the requester's suggestion; 0.65 for R549). Given a
  real, price-neutral gap of R549's size, the extra daily price-gap noise (a few tens of bp per coin-day at weight at most 1/10)
  lowers the lag-20 t, and the conjunction with both halves positive and a top-10-day share below 0.5 removes more. **The
  missing-price rule lowers it a little further:** dormant listings such as ENA (4 daily bars in the window, zero funding
  prints) and coins with missing days (ADA, AVAX, LINK, HYPE, TAO, ASTER) now earn nothing on those days instead of the funding
  gap with no price risk, so the funding that a real gap would pay is smaller and the t statistic and the 2x net fall with it.
  The 0.08 reduction is a judgement, not a computation: no price statistic exists to size it, and a smaller loss is possible
  because the portfolio is capped at 1/10 per coin.
- **Size under no persistent edge (alpha) = 0.015:** about 0.025 for t >= 2 one-sided, times the chance that both halves are
  positive and the top-10-day share is below 0.5; this also covers the case where the price leg exactly cancels the gap.
- **P(DATA_PASS) = pi x power + (1 - pi) x alpha** = 0.25 x 0.52 + 0.75 x 0.015 = 0.141, rounded to **0.14**. PPV = 0.13 / 0.141 =
  0.92.
- **Known upward consideration, disclosed rather than priced in:** daily-close prices on a thin market are noisy but not
  drifting, and a persistent premium that is not converged would pay twice. **Known downward considerations:** the price legs
  are the part R549 left out because it was the part that failed in R525, a flagged mark mismatch above 2% on many days
  would mean the two daily closes are not the same instrument price, and dormant or gappy listings now earn nothing on their
  missing days (the reason for the 0.52).
- Above 10 percent, so no separate argument for a cheap null is needed; the lane is cheap anyway (about 26 requests, no capital).

## Pre-mortem: "it failed because..."

1. **The price legs give the gap back (R525).** The funding gap is a premium that converges, so the long-cheap/short-dear
   price legs lose about what the funding paid and the 2x net is about zero before costs.
2. **Bitstamp's daily close is a last trade in a thin market** (many coin-days under 50k USD notional), so it is stale or
   noisy, the guard flags many coin-days above 2%, and the price leg is noise whose weekly mean-reversion the lag-20 t does not fix.
3. **The equal-notional daily rebalance is free and drift-free in this model, and it is not in life.** A DATA_PASS here
   overstates; a NULL here is not rescued by it.
4. **One regime or a few days decide it** (a crash or a squeeze on one slot coin): the top-10-day share and the halves fail
   even when the mean is positive.
5. **Dormant or gappy listings earn nothing.** ENA has 4 daily bars in the window and zero funding prints, and six other coins have
   missing days, so under the primary rule their coin-days earn nothing while the position and the cost stay. If most of the
   funding gross sat on such days the 2x net falls and the share of funding gross from missing-price days (reported) says how
   much; `keep_funding_on_missing_price` shows what the earlier rule would have paid and must not be used to rescue a NULL.
6. **Clock mismatch:** funding prints sit some seconds after their hour and the Bitstamp daily bar closes at 00:00 UTC on its own
   last-trade clock, so the price move and the funding interval are not the same 24 hours to the second; only the day-level sign persists.

## Outputs (exact)

`experiments/bitstamp_px_v1/results/` (written only by the real run, to a temporary directory renamed into place after the
second verification passes; the run refuses when `results/` already exists):

- `summary.json`: ids, `trials: 1`, rule constants, coins used and skipped, per-coin and portfolio blocks at 1x, 2x and 3x, the
  decision with its inputs, components, bases, correlation, mismatch, volume, bootstrap and weekday blocks, the missing-price
  variant `keep_funding_on_missing_price` at 1x, 2x and 3x, the missing-price counts and funding shares, the pinned inputs and
  the notes above.
- `portfolio_daily.csv`: date, n_active, weight, funding_earned, price_earned, turnover, net at 1x, 2x, 3x.
- `coin_days.csv`: date, coin, S, G, trailing mean, both prices, both returns, price gap return, mismatch, flag, Bitstamp
  notional, `price_missing`, earned funding and earned price (both 0 on a missing-price coin-day) and `funding_if_kept`, one
  row per coin and overlap day.

## Multiplicity

1 trial; 0 tested variants (the "without flagged" and `keep_funding_on_missing_price` variants are reported only, with no gate);
no parameter search. The signal parameters, the 13 coins, 10 slots, costs, the 2% guard, the lag 20, the 0.5
share cap, the bootstrap block and every threshold are fixed here before any price value is read. Program trials so far:
9,785,839 (raw sum of `registry/rounds.csv` read by `lab.registry.program_trials`, bookkeeping, not an effective independent-
test count; R550 will make it 9,785,840). The registry row, the method row M574 and the forecast row are the owner's to
append; this lane does not write them.

## Stop rules

- This authoring session creates exactly four files: this PREREG, `scripts/run_bitstamp_px.py`,
  `scripts/fetch_bitstamp_hl_prices.py` and `tests/test_run_bitstamp_px.py`. It creates no `PREREG.sha256`, does not freeze,
  touches no registry, methods, forecast or journal file and no existing file (`scripts/run_bitstamp_gap.py` is read
  only), writes nothing under `data/`, runs no fetch and computes no real-data statistic.
- The lane ends after one frozen run. No new coin, window, threshold, cost, slot count, guard or exclusion may be added
  after seeing a result; a changed idea is a new lane id.
- A failed second verification, a changed PREREG, a changed pinned file, a funding-only recomputation that differs from the
  pinned engine, a used coin without a price series or a data error stops the run with nothing written. The fix is a new fetch
  directory and a new lane, never an edit of a hashed file.
- No real orders, no money movement, no credentials, no deleted data.

## Selftest and tests

`.venv/bin/python -B scripts/run_bitstamp_px.py --selftest` builds synthetic fixtures only under `/tmp`, removes them, and
checks that `data/bitstamp_px`, `data/bitstamp_perps`, `data/bitstamp_gap` and `experiments/bitstamp_px_v1/results` are
unchanged. Each decision constant has a boundary fixture (audit L-08): the bar-open-to-axis-day mapping (the bar opened on d-1
is the price at d; the bar opened 2026-11-30 is never kept; both axis window edges); a hand-computed price leg for S = +1 and
S = -1 and the 1x/2x/3x arithmetic (L-09) for the portfolio and per coin, with funding-only, price-only and cost components;
the primary missing-price rule with boundary fixtures (each of P_B(d), P_B(d-1), P_H(d), P_H(d-1) missing, one missing price
killing exactly two coin-days, the day before the window and the last window day, the day after the window not read, a
dormant listing with four bars, a missing day with no position, missing days outside the overlap, two coins for the share of the
portfolio funding gross, and a flagged day overlapping a missing day in the "without" variant) with the funding, price and
net at 1x, 2x and 3x computed by hand for the primary rule, the `keep_funding_on_missing_price` variant and R549's
funding-only cross-check; the 2% guard at 102/100 (not flagged), 102.0001, 98 and 97.9999 and the
P_H denominator, the share and the without-variant on the flagged day, the day after and at both window ends; notional =
close x base volume with the 50k boundary and the 10th percentile; correlation and slope against numpy and an exact
"price loses the gap" fixture (slope -1); Newey-West lag 20 against an independent implementation (lags 19, 21 and 10 differ);
halves, top-10 share, the capital and stake bases and the bill; the bootstrap against an independent loop and block contiguity;
the weekday split; every decision boundary (t = 2, top share 0.5, zero net, each half, undefined values). It also runs the L-01
and L-02 pipeline on synthetic repositories: every kind of pinned file edited before the run, edited between the measurement
and the second check (nothing written, no temporary directory left), a PREREG edited or re-frozen during the run, a symlinked
file and parent directory, a used coin with no price series, a price manifest with failures, a window it does not cover, a
wrong row count, first or last bar or hash, an unlisted CSV, a bar after axis day 2026-11-30 inside a pinned file, an engine
that must come from the pinned bytes, and the absence of `--data` and `--out`.
`tests/test_run_bitstamp_px.py` repeats the unit-level checks, drives the fetch script against a stubbed HTTP function (paging,
notional, dedupe, forming bars, refusals, failures, page cap) and runs **mutation tests** (L-08): 118 edited in-memory copies of
the runner (flipped inequalities, shifted bars, wrong sign, dropped price leg, wrong capital basis, removed verifications, and
37 mutants of the missing-price rule and its variant: funding kept or zeroed on the wrong days, one venue or one end of the day
not checked, costs charged only on earning days, the variant equal to the primary or without its price leg or a cost level,
the "without" variant and the weekday, per-coin and component legs keeping funding, wrong counts, wrong share numerator or
denominator and so on), each of which must fail the runner's own `--selftest`.

## Interpretation choices (resolved in this PREREG, not by the data)

1. The price of axis day d is the close of the bar opened d-1; the requested fetch window includes the bar opened 2026-11-30,
   which is the seen-excluded axis day 2026-12-01 and is never read.
2. The decision NW lag is 20 on the calendar-day net series with NaN gaps (R549 used 10).
3. The guard is read at the axis day price (both endpoints of a return matter, hence the day-after rule in the "without"
   variant); "without" zeroes funding and price of those coin-days and keeps position and costs.
4. "Two-leg capital" divides the one-leg net by 2 (1x margin per leg); the "stake at 2x leverage" is capital = one-leg
   notional, so it equals the one-leg figure.
5. Volume is the notional of the Bitstamp bar closing at the axis day (the day the position earns on), over overlap days.
6. "Funding gap versus price gap changes" is the same-day Pearson correlation and OLS slope of `pg(d)` on `G_d` (and on the
   trailing mean), not R525's entry-gap regression.
7. A coin-day with a missing price leg earns nothing (funding and price are both 0), keeps its position and its costs, and is
   counted; the earlier rule (price leg 0, funding kept) is the reported-only variant `keep_funding_on_missing_price`. A used
   coin with no price series at all stops the run.
8. The bootstrap is a moving-block resample of the annualised 2x portfolio net with a fixed seed; the interval is 5th to 95th percentile.
9. The weekday is that of the axis day, whose return covers the previous 24 hours ending at its 00:00 UTC.
