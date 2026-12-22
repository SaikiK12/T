# Frontier scan: edges the lab never tested, ranked by EV per week, with four descriptive probes (2026-12-22)

Unit FRONTIER2 (resumes FRONTIER). Ids R860-R879, M1180-M1199, F400-F419, lane prefix `f_`. Code:
`scripts/frontier_scan.py` (probes), `scripts/frontier_fetch_binance_airdrops.py`,
`scripts/frontier_probe_prediction_sums.py`, `scripts/frontier_fetch_stable_klines.py`; tests
`tests/test_frontier_probes.py`. Every number below comes from `docs/reviews/frontier_scan_20261222/*.csv` unless cited.

## Résumé pour le propriétaire

- **Aucune lane enregistrée.** Le seul payeur net au-dessus de la barre, l'airdrop HODLer de Binance couvert par un
  short BNB sur Hyperliquid, rapporte 2,9 à 3,8 bp/jour sur l'échantillon décrit, mais Binance ne sert plus les
  résidents français depuis le 1er juillet 2026. Il est inaccessible pour toi.
- **M297 (short après airdrop, sur Hyperliquid)** est le meilleur candidat accessible : +11,7 % par événement à
  30 jours après funding et coûts, mais sur 22 événements, t 1,49, et le pire cas fait -72 %. Il ne reste que
  8 événements réservés, soit une puissance de 0,23. Ce n'est pas décidable, donc c'est une proposition.
- **Marchés de prédiction** : sur un instantané, aucun panier valide n'est positif après frais. Kalshi et Polymarket
  sont de toute façon fermés depuis la France.
- **Rachat de stablecoins décrochés** : environ 0,5 bp/jour au-dessus du cash, au mieux. La moitié vient de primes
  USDT de 2019, et UST efface tout le gain.
- **Prochaine étape** : vérifier les programmes earn/launchpool des plateformes agréées MiCA (Kraken, OKX EEA,
  Bybit EU). Cela reprend le pari 1 de process_v2.

## Data split (declared and committed in f480f3e3d before any return or yield statistic)

- **Binance airdrop events** (`data/frontier_binance_airdrops/events.csv`, 136 announcements 2020-10..2026-06):
  - described: events whose `price_day` is before **2025-07-01** (90 rows);
  - unread, kept for a possible frozen test: every event with `price_day` on or after 2025-07-01 (46 rows). No
    price, return or yield of these rows was computed, printed or plotted. Only symbol, program, date and
    Hyperliquid listing status were counted, for coverage.
  - Day-29 closes of June 2025 events fall in July 2025. They belong to described events.
- **Prediction-market sums** (`data/frontier_predmkt_20261222/`): one live snapshot at 2026-12-22T01:13:25Z,
  described as a snapshot. A test needs forward snapshots taken after a freeze.
- **Stablecoin klines** (`data/frontier_stable_1d/`): only months up to 2025-06 were fetched.

## 1. The two probe scripts, verified

- **Polymarket fees were zero in the first build (bug, fixed).** Polymarket charges takers `C x rate x p x (1-p)`.
  The rate is 0.05 for elections, sports, finance, tech and other markets, 0.01 for crypto, politics, economics,
  culture and weather, and 0 for geopolitics ([docs.polymarket.com/trading/fees](https://docs.polymarket.com/trading/fees),
  fetched 2026-12-22). The gamma record of each market carries `feeSchedule.rate`: 7,878 of the 8,112 markets in
  the snapshot's negRisk events have a nonzero rate.
  - The fixed script reads the rate per market. Fee-positive YES baskets fall from 20 to 17, NO baskets from 4 to 0.
- **Buy-all-YES is only an arbitrage on an exhaustive set**, and neither API says whether a set is exhaustive.
  "Who will the next Pope be?" lists 7 names (YES asks sum to 0.31). The script now labels these edges as
  candidates. Buy-all-NO needs only exclusivity.
- **Kalshi fee**: `ceil_to_cent(0.07 x C x P x (1-P))`. The schedule's own example (100 contracts at 40 cents pay
  $1.68) is a test. Some Kalshi series use other multipliers; they were not read. The Kalshi columns of the offline
  rebuild (`--from-raw`) equal the first build on all 6,827 events.
- **Airdrop parser**: the fixtures cover HODLer, Launchpool and Megadrop texts, the CMS JSON body and kline files in
  milliseconds and microseconds.
  - **Valuation bug (fixed in the probe):** Binance quotes CAT per 1,000 tokens (`1000CAT`). Valuing 1.143e12 CAT
    at the 1000CAT price inflated the 12-month airdrop total from $1.24 bn to $53 bn.
  - **Coverage limits:** the CAT+PENGU announcement parses CAT only. 7 Launchpool rows have no parsed reward.
    Megadrop SOLV and KERNEL have no listing-day close.
- Provenance: `docs/provenance/frontier_binance_airdrops.json` (496 files), `frontier_predmkt_20261222.json`
  (77 files), `frontier_stable_1d.json` (303 files). All three folders are linked in the pool.

## 2. What the lab has already touched (registry/rounds.csv, `python -m lab find`)

| Family a 2k-50k EUR trader can reach | Lab status |
|---|---|
| Cross-venue funding carry | R510/R527 forward PASS (Kraken+HL), R600 NULL, R509 running |
| Spot-perp and dated basis | R601 NULL; CME basis against the perp: R501/R502 registered, never run; R370 |
| House vaults, perp-DEX LP tokens hedged | R446/R447 forward; M509 PARTIAL (R449); vaults review: JLP hedged 1.52, GM hedged 1.87 bp/day |
| LST discounts, Pendle PTs, Boros locks | R553/R555, R549/R551/R554, R412/R413 |
| Stablecoin lending, failure rate | R752 FAIL; R550 registered |
| Listing, delisting, unlocks | R188/R189 NULL, R267 NULL, R181 CONFIRMED, R265 PARTIAL, R266 forward |
| New-listing funding | R516/R517 running |
| Token buybacks | R486 NULL (LIT); M518 BLOCKED |
| Korean premium | R282 NULL (M268); Upbit/Bithumb history in `docs/provenance/upbit_hist.json` |
| Options vol premium, event straddles | R411, R751 NULL, R755 PARTIAL |
| Micro, lead-lag, maker | R700 NULL, R701 BELOW_COST, R702 frozen |
| Macro releases, ETF fixing hour, CME weekend gap | R750 PARTIAL, R651 NULL, R432 NULL |
| Points programs | measured: `research/intake/points_value_20261121.md` (1-3 bp of volume at launch) |
| Collateral yield | process_v2 bet 1; FUNDMATH: Kraken EEA counts Earn balances as collateral |
| **Never tested** | **HODLer/Launchpool yield, M297, prediction-market sums (M098/M291 BLOCKED), depeg buying, hedged AMM LP, EU ETP premium, put-call parity (M248 BLOCKED), EEA earn/launchpool programs** |

## 3. The never-tested candidates

| Candidate | Who pays, why it persists | Magnitude seen (source) | Data (probed) | Access from France, capital | Decidable? |
|---|---|---|---|---|---|
| Binance HODLer + Launchpool yield, BNB hedged short on HL | Projects pay Binance in tokens for distribution; Binance passes them to BNB holders to support BNB demand | Launchpool rewards above $1.75 bn in 2024 ([Binance blog](https://www.binance.com/en-IN/blog/launchpool/3049598815029791791)); probe below | CMS API and data.binance.vision work; HL funding in pool | **Closed**: Binance France stopped services on 2026-07-01 and closes accounts on 2026-12-31 ([Binance Square, quoting the client email](https://www.binance.com/en-IN/square/post/338065974992962); [cryptobriefing](https://cryptobriefing.com/binance-france-close-accounts-fees-november/)) | Yes from history; denominator uncertain |
| M297 post-airdrop short | Airdrop recipients and farmers sell a known supply | Probe below | Same as above; HL funding per coin in pool | Open: HL perps, non-custodial; 2k EUR enough | No: 8 reserved events |
| Prediction-market multi-outcome sums | Retail traders on single legs; fragmented books | Probe below (snapshot) | Kalshi events API and Polymarket gamma/CLOB work from here | **Closed**: France is a restricted jurisdiction in Kalshi's member agreement ([help centre](https://help.kalshi.com/en/articles/14026044-can-i-trade-on-kalshi-from-outside-the-united-states) points to it; lab card `research/intake/cards/SRC1103-028.md:21`; PDF not fetchable here); ANJ blocks Polymarket | Only with forward snapshots |
| Depeg buying (fiat-backed stablecoins below 0.99) | Holders who need liquidity in a panic pay the buyer to carry the default risk | Probe below | data.binance.vision works; Kraken history not fetched | Open for USDC/EURC on Kraken; USDT restricted in the EEA (not checked here) | No: 1-2 reachable events in 6.5 years |
| Hedged AMM LP | Noise traders pay fees; arbitrageurs take LVR from LPs | Not measured here | DefiLlama yields in pool (`defi_yields`) | Open (DEX), gas on L2 | Slow |
| EU crypto ETP premium/discount | Market makers keep ETPs near iNAV; only APs create and redeem | Not measured here | Not probed | Open (Euronext/Xetra ETPs) | Low value |
| Put-call parity across Deribit, OKX, Binance | Rare dislocations | Not measured here | Deribit windows in pool | Binance closed; OKX EEA has no options; Deribit not checked | Low value |
| EEA earn and launchpool programs | Venues pay for deposits and listings | FUNDMATH: Kraken USDG up to 6.15% fixed | Not probed (terms pages) | MiCA venues: Kraken, OKX EEA, Bybit EU (programs not checked) | Yes, by terms |

## 4. Ranking by EV per week (process_v2 section 5 method, with an access factor)

EV per week = 20,000 EUR x net %/yr if real x P(real) x P(access from France) / weeks of work (`ev_per_week` in
`scripts/frontier_scan.py`, written to `ranking.csv`). The inputs are judgment anchored on the probes: a ranking.

| # | Candidate | Net %/yr if real | P(real) | P(access) | Weeks | EUR/yr per week | If access were 1 |
|---|---|---|---|---|---|---|---|
| 1 | EEA earn/launchpool programs (overlaps process_v2 bet 1) | 2.0 | 0.5 | 0.5 | 1 | 100 | 200 |
| 2 | M297 post-airdrop short on HL, 30 days | 3.0 | 0.15 | 1.0 | 1 | 90 | 90 |
| 3 | Depeg buying overlay on stable cash | 0.5 | 0.3 | 1.0 | 1 | 30 | 30 |
| 4 | Points farming (already measured: 1-3 bp of volume) | 2.0 | 0.2 | 1.0 | 3 | 27 | 27 |
| 5 | Hedged AMM LP | 2.0 | 0.1 | 1.0 | 2 | 20 | 20 |
| 6 | EU ETP premium/discount | 0.5 | 0.05 | 1.0 | 1 | 5 | 5 |
| 7 | Put-call parity | 1.0 | 0.05 | 0.5 | 2 | 2.5 | 5 |
| 8 | Binance HODLer yield, hedged | 8.0 | 0.6 | 0.0 | 1 | 0 | **960** |
| 9 | Prediction-market sums | 0.5 | 0.1 | 0.0 | 1 | 0 | 10 |

Not ranked because they already have lanes: CME basis (run R502), new-listing funding (R516/R517), buybacks (R486).
Probed here: #2, #3 and #8, plus #9 because its data were on disk. #1 is a terms check with no data; it was left
for the next unit.

## 5. Probe A: Binance HODLer and Launchpool yield per BNB (#8; described events only)

- **Window:** the last 12 described months, 2024-07-01..2025-06-30. Each airdrop is valued at its listing-day close.
  Launchpool counts only the BNB pool's share, taken as 0.8 (WCT's text says 85%).
- **Total value:** HODLer paid $738 m over 25 events, or 1.147 m BNB-equivalent (0.919 m at day-6 prices).
  Launchpool paid $506 m over 14 priced events, or 0.821 m BNB (0.687 m at day 6).
- **The denominator** (total BNB sharing an airdrop) is in no announcement. Three independent anchors give 15-19 m BNB
  (search snippets read on 2026-12-22; the pages were not opened):
  - BANANA (2024-07): a user with 140 BNB got 7.4 BANANA ([Binance Square](https://www.binance.com/en/square/post/11006248964394)).
    The 800,000 BANANA reward then implies 15.1 m BNB.
  - WCT Launchpool (2025-04): 0.0190 WCT per BNB per hour ([Binance Square](https://www.binance.com/en/square/post/22921792550969)),
    against an 8.5 m WCT/day BNB pool (the article text). That implies 18.6 m BNB.
  - Portal Launchpool (2024-02-26): $6.16 bn of BNB staked ([Decrypt](https://decrypt.co/218764/portal-record-binance-launchpool-gaming-token-airdrop))
    at $401.6. That implies 15.3 m BNB.
- **Per-BNB yield at 15-19 m BNB:** HODLer 6.2-7.6 %/yr, Launchpool 4.4-5.4 %/yr. The total is 10.6-13.0 %/yr
  (2.9-3.6 bp/day) at listing-day closes, and 8.6-10.6 %/yr (2.4-2.9 bp/day) when sold at the day-6 close.
  `hodler_yield.csv` also brackets 10 m and 30 m BNB.
- **Hedge:** a BNB short on Hyperliquid received +5.49 % funding over the same 12 months (1.50 bp/day; 29 % of
  hours negative).
  - The book is BNB in Simple Earn plus an HL short with one third of notional as margin.
  - It nets (2.4..3.6 + 1.5) / 1.33 = **2.9-3.8 bp/day on total capital**. That is above cash (1.1) and the bar (1.52).
  - Entry and exit fees, about 30 bp a year (0.08 bp/day), are negligible.
- **Risks:** custody at Binance; a BNB squeeze against the short; program changes; one hot year in sample.
- **Verdict for the owner: not reachable from France.** The 46 unread events (2025-07..2026-06) stay reserved, in
  case access changes.

## 6. Probe B: M297, short after the airdrop (#2; described events only)

- **Method:** listing-day Binance spot close to the day-6 and day-29 closes, minus BTC over the same days. The
  short's excess is shown in bp, with t clustered by calendar day. HL funding is paid or received by a short.
- **Costs:** 2 x (4.5 bp HL taker + 10 bp slippage) at 1x, then 2x and 3x (`m297_summary.csv`).

| Set | n | 7 d short excess (t) | 30 d short excess (t) | HL funding, 30 d | Worst 30 d |
|---|---|---|---|---|---|
| All described | 68 | +795 bp (2.21) | +1,455 (2.41) | -235 (28 events) | -22,324 |
| HODLer | 25 | +1,876 (3.95), 88% fell | +3,404 (6.04) | -621 (12) | -3,518 |
| Launchpool | 43 | +167 (0.37) | +322 (0.37) | +55 (16) | -22,324 |
| HL perp live at listing day | 22 | +80 (0.12); with funding -131 | +1,472 (1.93); with funding +1,198 | -274 (22) | -7,233 |

- **What the owner can trade:** only the last row, because HL is the reachable venue. At 7 days it loses after HL
  funding. At 30 days it nets **+1,169 bp per event after funding and 1x costs** (median +902, sd 3,689, t 1.49).
  - This is the best of 8 cells.
  - Its parent rule, the new-listing short (R188/R189), failed its holdout.
- **Power (lab.power):** only 8 reserved events had an HL perp by the listing day. That gives power 0.23 at the seen
  mean and an MDE of 3,243 bp. 62 events are needed for 80% at the seen mean, and 247 at half of it. At about 8 events
  a year, the lane cannot decide by any read date. **Not registered** (section 9).

## 7. Probe C: prediction-market multi-outcome sums (#9; snapshot 2026-12-22T01:13:25Z)

| Venue, basket | Events | Positive after taker fees | Size of the positive ones |
|---|---|---|---|
| Kalshi, buy every NO (valid on any exclusive set) | 6,827 (6,618 quoted) | **0** (best -0.66 cents) | - |
| Kalshi, buy every YES, any set | 6,818 quoted | 71 (exhaustiveness unverified) | median 1.1 cents |
| Kalshi, buy every YES, YES bids sum >= 0.95 | 3,519 | 12, all two-outcome 2028 state presidential races | 0.04-1.7 cents per $1, 1,052 days to close |
| Polymarket, buy every NO (bid proxy) | 416 (236 quoted) | **0** (best -0.17 cents) | - |
| Polymarket, buy every YES, any set | 407 | 17 (16 in augmented sets with placeholder outcomes) | CLOB: thinnest leg $0.04-$555 |
| Polymarket, YES on non-augmented sets with bids >= 0.95 | 19 | **0** | - |

- **No valid basket pays after fees in this snapshot.** The best near-exhaustive Kalshi basket earns 1.7 cents per
  dollar over 1,052 days, about 0.16 bp/day. Even that leaves out a third-party winner.
- A test needs forward snapshots and resolution wording read per event. Both venues are closed to French residents,
  so the lab should not spend more on this.

## 8. Probe D: depeg buying (#3; Binance daily closes against USDT, 2019-01..2025-06)

- **Rule:** buy at a daily close below 0.99; sell at the first close at or above 0.998, or at day 30. Costs are an
  assumed 20 bp per side (not read from a fee page).
- **13 episodes** (`depeg.csv`):
  - 12 were fiat-backed: USDC 3, TUSD 4, PAX/USDP 4, FDUSD 1. 11 of them repegged within 2-14 days, at +87 to
    +413 bp gross. TUSD in 2024-01 lost 17 bp after 30 days.
  - UST (algorithmic) lost 6,740 bp gross in 4 days.
- **Fiat-backed total, net:** +1,207 bp at 1x over 6.5 years, or 0.51 bp/day over cash if the whole cash pile went
  into every episode. That falls to 0.31 bp/day at 2x costs and 0.10 at 3x.
  - Five of the 12 episodes (2019-01-06 and 2019-05-26) hit USDC, PAX and TUSD on the same days, which points to a
    USDT premium rather than a depeg of the coin bought.
  - USDT is restricted for EEA clients. The episode a French account could have traded is USDC on 2023-03-11
    (+373 bp net), so 0.16 bp/day.
- **Reading:** an overlay worth at most 0.1-0.5 bp/day, with a tail. A rule that cannot tell UST from USDC ex ante
  loses more than everything. Not a lane. R550 (durable-failure rate) is the right home for the tail.

## 9. Lane decision and proposals

- **No lane registered**, and no forecast row. Only #8 clears the cash bar after costs with a mechanism, and the
  owner cannot reach it. #2 clears it in point estimate only, at t 1.49, and with 8 reserved events it cannot
  decide (section 6).
- **R860 `f_frontier_probe_v1`** records this unit's descriptive looks: DONE, DATA_PASS, 9 trials (8 M297 cells and
  the depeg rule). The HODLer yield and the snapshot are measurements. R861-R879, M1180-M1199 and F400-F419 are
  unused.
- **Proposals:**
  1. **Check the EEA earn and launchpool terms (#1)** on Kraken, OKX EEA and Bybit EU: availability in France, lock,
     collateral use, and the MiCA Art. 50 limit on interest for e-money tokens. This is a desk check that extends
     FUNDMATH.
  2. **M297 on HL as a monitor, not a test.** Record every Binance airdrop with an HL perp at listing from
     2026-07-01 forward, with the 30-day short's net after funding. Then read once with the 8 reserved events, when
     n reaches 62 (about 2033 at today's rate). Only a pooled venue set (HL + Kraken Futures + Lighter) could make
     it decidable sooner. That needs its own power study.
  3. **HODLer yield, if access ever changes:** freeze a test on the 46 reserved events. Use the per-BNB yield at
     15 m and 19 m BNB, plus the HL hedge funding, and read it against 1.52 bp/day.

## 10. What was not checked

- The Kalshi member agreement itself (the PDF came back as an HTML challenge), and an official Binance support page
  on the France exit. Both claims rest on secondary sources plus the lab card.
- The total-BNB denominator beyond three anchors (two are user posts). The per-BNB yield scales with 1/denominator.
- Exhaustiveness of any prediction set, Kalshi series fee multipliers, Kalshi interest on positions, and MECNET
  collateral netting.
- M297 prices are Binance spot, not HL perp fills; HL listing dates come from the pool's funding files.
- The depeg cost of 20 bp per side, Kraken's stablecoin history, and USDT restrictions in the EEA.
- No series was compared with a second source; none of these numbers feeds a verdict.
