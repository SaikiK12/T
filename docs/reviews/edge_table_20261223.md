# Edge table: who pays, where, and the empty cells (2026-12-23)

Kiro unit MENDELEEV, wave 9, branch `kiro/w9-mendeleev`. A reading and mapping unit: no market test, no round, no
forecast. Files: the classification `research/discovery/edge_table.csv` (one row per method),
`research/discovery/edge_rounds.csv` (one row per round), the candidates `research/discovery/edge_candidates.csv`,
the generated view [`research/discovery/edge_table.md`](../../research/discovery/edge_table.md), the script
`scripts/edge_table.py` (13 known-answer tests in `tests/test_edge_table.py`), the probes
`docs/reviews/edge_table_20261223/probes.json`, and the owner's checklist
[`docs/guides/DECOUVERTE.fr.md`](../guides/DECOUVERTE.fr.md). New method rows M1209-M1214, M1188, M1189, M1109, M1114
and M1119, all UNTESTED.

## Résumé pour le propriétaire

- **Ce que j'ai fait.** J'ai rangé les 595 idées (méthodes) et les 388 expériences du labo dans un tableau à deux
  entrées, comme Mendeleïev avec les éléments : en ligne, **qui paie et pourquoi il continue de payer** (15 familles) ;
  en colonne, **où** (15 endroits : perpétuels des plateformes centralisées, perpétuels décentralisés, staking,
  coffres, options, actions tokenisées, etc.). Chaque case donne le nombre d'idées, les réussites et les échecs.
- **Ce que dit le tableau.** Sur 253 expériences décidées, 39 ont réussi (15 %). Les lignes qui réussissent le plus
  souvent : la **segmentation** (des clients enfermés d'un côté d'une frontière, par exemple Kraken réglementé UE
  face à la DeFi) 6 sur 18 (33 %), le **financement** (des acheteurs à levier qui paient pour rester) 15 sur 53
  (28 %), les **artefacts de règles** (formules de financement, planchers) 5 sur 21 (24 %). Les familles
  « prédire le prix » font bien moins : comportement 7 sur 53 (13 %), information et vitesse 3 sur 28 (11 %).
  Zéro réussite en TradFi (0 sur 11), ETP (0 sur 6) et coffres (0 sur 7 tests décidés ; les gains HLP/LLP mesurés viennent de tests encore ouverts).
- **Les gains réels du labo viennent tous de quelqu'un qui paie pour une raison qui ne disparaît pas** : des
  acheteurs à levier (le portage Kraken + Hyperliquid, environ 3,97 pb par jour sur 30 jours de papier), des traders
  liquidés (les coffres HLP/LLP, environ 2,9 pb par jour en 2026), des vendeurs pressés qui ne veulent pas attendre la
  file de retrait (BNSOL, +0,92 pb par jour, +0,47 avec les remplissages partiels), un protocole qui verse le staking
  (2,89 pb par jour en historique, mais 0,48 en 2026). Aucun ne vient d'une prédiction du prix.
- **143 cases sur 225 sont vides.** Le labo a presque tout cherché sur les perpétuels (400 idées sur 595) et presque rien
  sur le temps d'attente (2 idées), le collatéral (0), les programmes de points (8) ou les ponts (1).
- **La méthode pour trouver la suivante** tient en six questions (voir le guide `DECOUVERTE.fr.md`) : qui paie ?
  pourquoi continue-t-il ? quelle règle pousse le prix hors de sa juste valeur ? quel frottement éloigne les
  concurrents ? est-ce que tu peux atteindre les deux côtés ? où est la prochaine copie de la même case ?
- **24 candidats** sortent des cases vides et des anomalies. Les 5 meilleurs par score : (1) staking de HYPE couvert
  par une vente du perpétuel HYPE ; (2) staking chez Kraken de petites cryptos, couvert par une vente sur
  Hyperliquid ; (3) financement des perpétuels d'actions de Hyperliquid le week-end, quand le prix de référence est
  figé ; (4) taille du portage selon la volatilité passée ; (5) rabais des jetons de restaking quand une saison de
  points se termine. Chacun a un test sur données déjà publiques (avant le 2026-10-01) ; aucun n'est testé ici.
- **Ce que ça change pour toi : rien en argent réel.** La prochaine étape utile : tester (1) et (2) sur les données
  déjà dans le labo, environ une heure chacun.
- **Limites.** Le rangement est fait par mots-clés : sur un échantillon de 30 lignes, 3 ne sont pas dans la case que
  j'aurais choisie (10 %). Beaucoup de cases ont 1 à 4 expériences décidées, donc leurs taux sont très incertains (les
  intervalles sont donnés). Les tailles attendues des candidats sont des ordres de grandeur, pas des mesures.

## 1. The table: counts and base rates

Source: `python scripts/edge_table.py` (view `research/discovery/edge_table.md`, which also has the full 15 x 15
matrix and the method and round ids of every cell). 595 methods, 388 rounds: PASS 39, PARTIAL 44, FAIL 170, OPEN 135.
Rate = PASS / (PASS + PARTIAL + FAIL), Jeffreys 95% interval; a round linked from several cells counts once in each.

| Row: who pays | Methods | Decided | PASS | PARTIAL | FAIL | Rate | Jeffreys 95% | Best net bp/day (source) |
|---|---|---|---|---|---|---|---|---|
| Financing premium | 55 | 53 | 15 | 24 | 14 | 28% | 18–41% | none measured net |
| Liquidity-provision premium | 23 | 8 | 1 | 1 | 6 | 12% | 1–45% | – |
| Insurance and backstop premium | 34 | 16 | 1 | 1 | 14 | 6% | 1–26% | +2.90 HLP+LLP 2026 in sample (`campaign_state_20261222.md:23`) |
| Forced flow | 71 | 37 | 5 | 4 | 28 | 14% | 5–27% | +1.81 then +0.33, R516 listing phase, dried up (`xfund_listing_v1/FINDINGS.md:45`) |
| Rule and design artefact | 20 | 21 | 5 | 2 | 14 | 24% | 10–45% | – |
| Segmentation | 36 | 18 | 6 | 3 | 9 | 33% | 15–56% | +3.97 R510 CARRY_KHL forward look 1 (`campaign_state_20261222.md:20`) |
| Incentive programme | 8 | 1 | 0 | 0 | 1 | 0% | 0–85% | – |
| Protocol cash flow | 12 | 3 | 2 | 0 | 1 | 67% | 18–96% | +2.89 R884 at 2x, gate 0; 2026 only 0.48 (`yield_triangle_20261223.md:51`) |
| Liquidity-for-time premium | 2 | 1 | 1 | 0 | 0 | 100% | 15–100% | +0.92 R553 BNSOL in sample (`lst_discount_v1/FINDINGS.md:23`) |
| Collateral transformation | 0 | 0 | 0 | 0 | 0 | – | – | – |
| Information and speed | 71 | 28 | 3 | 1 | 24 | 11% | 3–26% | – |
| Behavioural | 97 | 53 | 7 | 6 | 40 | 13% | 6–24% | – |
| Classic risk premia | 46 | 21 | 3 | 1 | 17 | 14% | 4–33% | +3.6 R573 trend 2020-2026 (t 1.97); decayed |
| Credit and depeg premium | 1 | 1 | 0 | 1 | 0 | 0% | 0–85% | – |
| No payer (multiplier, tool) | 119 | 46 | 3 | 8 | 35 | 7% | 2–16% | – |

| Column: where | Methods | Decided | PASS | PARTIAL | FAIL | Rate | Jeffreys 95% |
|---|---|---|---|---|---|---|---|
| CEX perps | 342 | 137 | 20 | 18 | 99 | 15% | 9–21% |
| DEX perps | 58 | 52 | 15 | 15 | 22 | 29% | 18–42% |
| CEX spot | 17 | 14 | 4 | 3 | 7 | 29% | 11–55% |
| DEX spot, AMMs | 3 | 0 | 0 | 0 | 0 | – | – |
| Lending, money markets | 3 | 3 | 1 | 0 | 2 | 33% | 4–82% |
| LSTs, LRTs, restaking | 16 | 4 | 3 | 0 | 1 | 75% | 28–97% |
| Stablecoins, synthetic dollars | 7 | 2 | 0 | 0 | 2 | 0% | 0–67% |
| Options, volatility | 38 | 21 | 1 | 4 | 16 | 5% | 1–20% |
| Dated futures, term structure | 12 | 8 | 1 | 3 | 4 | 12% | 1–45% |
| Tokenized stocks, RWAs, commodities | 36 | 23 | 4 | 3 | 16 | 17% | 6–36% |
| Crypto ETPs and ETFs | 11 | 6 | 0 | 1 | 5 | 0% | 0–33% |
| Bridges, wrapped assets | 1 | 1 | 0 | 0 | 1 | 0% | 0–85% |
| Launchpads, airdrops, points | 2 | 0 | 0 | 0 | 0 | – | – |
| Vaults, structured products | 17 | 7 | 0 | 0 | 7 | 0% | 0–29% |
| TradFi (CME, equities, FX) | 32 | 11 | 0 | 0 | 11 | 0% | 0–20% |

Reading:
- **82 of 225 cells hold a method, 58 a decided round and 25 a pass.** The passes concentrate in four cells: financing
  x DEX perps (6 of 18), financing x CEX perps (5 of 19), segmentation x DEX perps (4 of 7), segmentation x CEX perps
  (3 of 6). Behavioural x CEX perps has 4 passes but in 42 decided rounds (10%).
- **The "who pays" rows separate better than the "where" columns.** Rows with a named, persistent payer (financing,
  segmentation, design, protocol, time) pass 29 of 96 decided rounds (30%); rows that predict prices from information
  or behaviour pass 10 of 81 (12%). These are row sums, so a round linked from two rows counts twice. The lab's selection is not random (carry lanes were refined in sequence), so
  part of the gap is the lab's own learning; it is still the strongest regularity in the record.
- **Empty or thin rows with a positive neighbour:** liquidity-for-time (2 methods, 1 pass of 1), protocol cash flow
  (12 methods, 2 of 3), collateral transformation (0), incentive programmes (8 methods, 1 decided). These are the
  holes the candidates come from.

## 2. How the classification works, and how wrong it is

- **Mechanism**, first rule that fires: a manual override (5 rows: CARRY_KHL M553/M556, R516's M557, R570's M581,
  R800's M1100, each with its reason in the CSV); a precise keyword in the method's own text (credit, time, incentive,
  insurance, protocol, segmentation, design; 204 rows); the method's curated EDGE_MAP family (`registry/
  edge_map_links.csv` mapped once to a row; 363 rows); a broad keyword (forced, classic, behaviour, info, liquidity,
  financing, collateral, none); a fallback "no payer" (23 rows).
- **Location**: the first of 15 ordered keyword rules on the method and data text (390 rows), else CEX perps, the
  lab's core venue (200 rows); a second location is kept when another rule also fires.
- **Round outcome**, first rule that fires: registry CONFIRMED; registry notes "Frozen verdict PASS (gate 0)"; NULL;
  notes starting FAIL; PARTIAL; then, because the registry is append-only and lags, the methods' `rid` annotation
  ("R508 PASS (FINDINGS ...)", the most cautious one when several disagree, 26 rounds) and the lane's FINDINGS
  headline when one round owns the folder (19 rounds); else OPEN.
- **Rounds take the cells of the methods that link them** (315 rounds); 73 rounds that no method links are
  classified from their own title, with the lane family as the default.
- **Error check**: two random samples of 25 and 30 rows. The first found systematic errors that I fixed in the rules
  ("stake" means the owner's capital in this lab, not staking; bare "value", "option", "gamma" and "Curve" were too
  broad; Deribit perps are not options). After the fixes, 3 of 30 rows sit in a cell I would not choose (M1240, a
  Kraken cost curve, under segmentation; M603, a world equity fund, under classic x CEX perps; M501, OKX stock perps,
  under TradFi instead of tokenized stocks): about 10%. Base rates per cell with fewer than 10 decided rounds should
  be read as orders of magnitude.

## 3. Reconstruction: how each paying result could have been found

| Result | Cell | Who pays, and why they keep paying | The first-principles path |
|---|---|---|---|
| CARRY_KHL (R507 -> R508 -> R510; R871) | segmentation x CEX perps (Kraken leg), HL leg in DEX perps | Kraken's perp traders on thin coins, whose book trades below world spot (INDEXGAP R894: the index term explains 0.03 of the variance; the 2026 compression is in the flow term); SIZING R871 puts +7.51 in Kraken's level and +0.14 in HL's design | List every venue the owner can reach; list who else can reach each; look for the same contract priced differently on venues whose users do not overlap. The owner's bridge position (EEA-regulated + DeFi) is the friction that keeps the gap open. Found by the lab as "R275's rule on a venue never read" (R507 Bitfinex) then "on two venues reachable from France" (R508). |
| HLP / LLP house vaults | insurance and backstop x vaults | Liquidated traders and hurried takers; the venue routes liquidations to its vault by rule | Ask who absorbs a venue's forced flow and whether you can own a share of the absorber. Returns come in bursts (HLP: 700 of 925 bp of 2026 in one fortnight, `campaign_state_20261222.md:24`), the signature of a backstop, so it pays a premium for a left tail (VAULTLVR R891). |
| R553 BNSOL passive quote | liquidity-for-time x LSTs | BNSOL sellers who want SOL now instead of waiting for the unstaking | Find a claim redeemable at a known value after a wait, and quote just under that value: the wait has a price. +0.92 bp/day in sample, +0.47 with partial fills (`lst_discount_v1/FINDINGS.md:6,23`). |
| R516 listing-phase carry (dried up) | forced flow x DEX perps | One-sided early demand on a new contract before arbitrage capital arrives | Ask where arbitrage capital arrives late: at births. It dried up as capital arrived faster; R570 found young contracts now pay less (T1 FAIL, T2 REVERSED). |
| R800 / R573 trend (decayed) | classic risk premia x CEX spot | Slow-moving investors (the time-series momentum canon) | Read the canon and replicate it on the longest history. R800 alpha t 3.58 in 2013-2019, t 0.51 in 2021-05..2026-09 (registry R800): a published, crowded premium gives a small player a low prior. |
| R884 hedged staking (cyclical) | protocol cash flow x LSTs | The protocol (issuance and fees) through staking; perp longs through funding when it is positive | Find cash flows paid to holders whatever the price, hedge the price, keep the flow. 2.89 bp/day 2023-06..2026-09 but 0.48 in 2026-01..09, because funding fell. |

## 4. The discovery heuristics (the checklist)

The six paths above use the same questions, in this order:
1. **Who pays?** Name the counterparty: a leveraged long, a liquidated trader, an impatient seller, a protocol, a
   hedger with a mandate.
2. **Why do they keep paying?** A mandate, a rule, impatience, a regulation, a programme. "They are wrong" is not a
   reason that lasts: behavioural rows pass 13%.
3. **What rule or constraint forces the price away from fair value?** A funding formula, an interest floor, an
   unbonding queue, a cooldown, a fixed auction hour, an oracle frozen at a close, a delisting deadline.
4. **What friction keeps competitors out?** KYC and regulation, lock-ups, venue risk, two accounts in two worlds,
   operational care. No friction means the gap is already gone (R516, R800).
5. **Does the owner reach both sides?** A French resident reaches EEA-regulated venues (Kraken) and DeFi. Regulated EU
   capital rarely touches DeFi and DeFi natives avoid KYC venues: CARRY_KHL lives in that gap.
6. **Where is the next instance of the same cell?** A new LST, a new venue, a new listing, a new points season, a new
   rule. CHANGELOG (`kiro/w9-changelog`, `research/discovery/changelog_20261223.csv`) is the feed of new instances.

Two lab checks close the loop: **is it already in the registry** (dedupe by cell, then by text), and **can the cheapest
test decide** (`lab.power.mde` against the expected size; if not, it is a monitor).

## 5. Anomalies, by abduction

Peirce's abduction: a surprising fact C is observed; if A were true, C would be a matter of course; so A deserves a
test. Each line names the mechanism that would make the fact unsurprising, and the test that could falsify it.

| Surprising fact (source) | Mechanism that would make it unsurprising | Falsifying test (candidate, row) |
|---|---|---|
| HL hours below the funding floor rose 17% (2024) -> 41% (2025) -> 47% (2026) (`method_atlas_econ_20261222.md:67`) | HL became the hedge venue of price-insensitive shorts (delta-neutral vaults, synthetic dollars, LST and carry hedgers) | Below-floor share per coin-month vs HL-hedged TVL, across coins and over time; no relation in both falsifies (K08, M1119) |
| Next month's net carry rises with realised variance, +0.55 bp/day per log unit (t 3.19) (`timing_20261223.md:63`) | Limits to arbitrage: margin needs rise with variance, arbitrage capital shrinks, the spread that pays it widens | Scale the carry by its margin need; a surviving slope falsifies the margin-price reading (K10, M1212) |
| LLP earns more on volatile days with a fatter left tail (VAULTLVR R891) | The vault is a backstop paid by forced flow and short the gap on what it inherits; capacity is slow to return after losses (reinsurance cycle) | Forward 30-day return after drawdown or outflow triggers vs unconditional (K11, M1189) |
| Young contracts pay less (R570 T1 FAIL, T2 REVERSED) | Airdrop recipients and insiders short young perps to hedge tokens they cannot sell | The effect should concentrate in airdropped or high-locked-supply tokens (K12, not registered: rank 15) |
| Kraken's discount sits on small, unstaked coins (R893); INDEXGAP R894: it is the perp trading below world spot | EEA-regulated bears and hedgers can short a small coin only through Kraken's perp: Kraken lists margin shorts on 249 of 1,441 pairs (probe P07) | Discount on coins with vs without a Kraken spot margin short (K07, M1214) |
| On thin coins (NEIRO, BRETT, SYRUP, BIO) Kraken's mark premium and funding disagree by 40-60 bp/day (INDEXGAP, orchestrator note 2026-12-23) | Funding reads impact bid/ask prices at a fixed notional; on thin, asymmetric books the impact mid departs from the mark | Funding minus mark premium vs book asymmetry at the impact notional, then a leg filter for CARRY_KHL (K24, M1188). Read only: placing orders to move an impact price would be manipulation |

## 6. Candidates from the holes, ranked

24 candidates (`research/discovery/edge_candidates.csv`: who pays, why, friction, access, data, cheapest test, size,
cost, power, prior art with URLs, probe, dedupe). Score = prior x expected size / test cost x access, with the prior
the mean of the row and column pass rates, each shrunk toward the lab-wide 0.154 with 10 pseudo-rounds (a row with
one decided round would otherwise rank first). MDE = `lab.power.mde(sigma, n, deff)`, one-sided 5%, 80% power, in the
candidate's unit. Sizes are my orders of magnitude, not measurements.

| Rank | Id | Candidate | Cell | Score | MDE80 (unit) | Expected | Prior art | Row |
|---|---|---|---|---|---|---|---|---|
| 1 | K23 | HYPE staking hedged with the HYPE perp | protocol x LSTs | 0.448 | 1.49 bp/day | 1.5 bp/day | known: a $17M staked-and-short position is reported; vault products exist | M1209 |
| 2 | K06 | Kraken-staked PoS alts hedged with an HL short | protocol x CEX spot | 0.377 | 1.57 bp/day | 1.5 | hedged staking is known; the regulated-staking + DeFi-short bridge looks uncrowded | M1210 |
| 3 | K01 | LST/LRT exit-queue discount, bought and redeemed | time x LSTs | 0.222 | 5.6 bp/episode | 0.8 | known (LSD basis papers) | duplicate of CHANGELOG's M1241 |
| 4 | K14 | HIP-3 equity-perp funding against a stale weekend oracle | design x tokenized stocks | 0.171 | 5.3 bp/weekend | 1.0 | known-but-uncrowded (oracle papers, no funding study found) | M1211 |
| 5 | K10 | Carry premium per unit of margin risk (variance-scaled sizing) | financing x DEX perps | 0.132 | 1.59 bp/day | 0.5 | known theory (He-Manela-Ross; Brunnermeier-Pedersen), uncrowded use | M1212 |
| 6 | K05 | Points-season-end exit discount | forced x LSTs | 0.116 | 179 bp/event | 1.0 | anecdotes (Renzo 2024-04); no systematic study found | M1213 |
| 7 | K07 | Short-sale constraint behind Kraken's discount | segmentation x CEX perps | 0.104 | 3.5 bp/day (two groups) | 0.5 | novel: no source links margin availability to funding | M1214 |
| 8 | K24 | Impact-price funding on thin Kraken books | design x CEX perps | 0.089 | 6.4 bp/day | 0.5 | novel: a lab anomaly | M1188 |
| 9 | K15 | xStock spot vs HIP-3 perp weekend basis | segmentation x tokenized stocks | 0.079 | 10.6 bp/weekend | 0.8 | known (weekend tokens price ~92% of the Monday gap) | partial duplicate of M1242, M515 |
| 10 | K11 | House-vault entry after drawdowns | insurance x vaults | 0.075 | 2.4 bp/day | 1.0 | known-but-uncrowded | M1189 |
| 11 | K09 | Ethena hedge-venue funding wedge | forced x CEX perps | 0.070 | 0.93 bp/day per sd | 0.7 | known-but-uncrowded | M1109 |
| 12 | K03 | Pendle PT fixed rate vs realised underlying yield | incentive x vaults | 0.069 | 236 bp/yr per market | 1.5 | known (Pendle's own docs) | M1114 |
| 13 | K08 | Hedger-venue rotation (HL below floor) | design x DEX perps | 0.060 | 9.2 pp per sd | 0.5 | known-but-uncrowded | M1119 |
| 14 | K04 | BTCfi wrapper discount during redemption delays | time x bridges | 0.059 | 7.2 bp/episode | 0.4 | known-but-uncrowded | – |
| 15 | K12 | Airdrop-hedger shorts in young contracts | forced x DEX perps | 0.051 | 5.3 bp/day per event | 0.5 | known advice | – |
| 16 | K13 | EU crypto ETP discount, hedged with a perp | segmentation x ETPs | 0.041 | 6.2 bp/trade | 0.5 | known (Fed note 2025-03-28); free price source blocked here | – |
| 17 | K19 | ETF fixing-window flow | forced x CEX spot | 0.037 | 4.1 bp/day | 0.4 | known (Kaiko) | – |
| 18 | K17 | Points-programme cash flow per dollar of OI | incentive x points | 0.034 | very wide | 1.0 | crowded | duplicate of M1244 |
| 19 | K16 | Lending rate-kink spikes | design x lending | 0.020 | 0.23 bp/day | 0.2 | crowded (aggregators) | – |
| 20 | K20 | Fiat-stablecoin depeg recovery | credit x stablecoins | 0.020 | 305 bp/event | 0.3 | known; 6 events: a monitor | – |
| 21 | K21 | MiCA deadline forced conversions | forced x stablecoins | 0.020 | 6.4 bp | 0.3 | known (arXiv 2607.09514: shares barely moved) | – |
| 22 | K18 | Friday option-vault auction IV dip | forced x options | 0.013 | 0.47 vol pts | 0.2 | crowded, decayed (2022 notes) | – |
| 23 | K02 | sUSDe cooldown discount | time x stablecoins | 0.011 | 2.3 bp/episode | 0.3 | dead: Ethena removed the cooldown on 2026-11-26; not offered in the EEA | duplicate of M1243 |
| 24 | K22 | Lending liquidation bonus | insurance x lending | 0.001 | 12 bp | 0.1 | crowded (MEV searchers) | – |

**Deduplication.** Against the registry: K01 = CHANGELOG's M1241 (same trade), K02 = M1243, K17 = M1244, K15
overlaps M1242 and M515; K14 differs from R470/R547/M515/M559 because none reads funding against the closed-market
oracle; K06 and K23 extend R884 (ETH/SOL LSTs only) and M1199 (a scanner spec, untested). The other session's
listing and EU-perp lanes (R516, R517, R570, R430, R441-R443, R515, R566) cover listing phases, so K12 is kept as an
anomaly test, not a trade. The other session's `docs/methods/fund_discounts.md` (funds that no longer redeem: UK
trusts, German property funds, French SCPI) covers that liquidity-for-time cell; K13 differs (ETPs still create and
redeem) and is adjacent, not a duplicate.

**Probes** (`docs/reviews/edge_table_20261223/probes.json`, each with URL, UTC time, HTTP status, bytes and sha256;
every request bounded before 2026-10-01 by its own parameters, checked in the summary field): 15 of 16 live probes
answered with rows dated before 2026-10-01 or with a static fact (coins.llama.fi stETH, sUSDe, ezETH, LBTC, HYPE, USDC charts; Hyperliquid funding
for ETH and for xyz:TSLA in 2026-09; Kraken AssetPairs; USDe supply; Deribit DVOL; data.binance.vision checksum;
CoinGecko categories; Pendle API docs; Kraken USDT/EUR trades from 2025-01-28). P10 (EU ETP daily prices) failed on
stooq (a JavaScript wall) and Yahoo (HTTP 400): posted as a BLOCK on the board. Seven held pool files are hashed
(H01-H07). The Pendle probe shows only that the API is documented, not the per-market history.

### The top 5 and their cheapest decisive test

1. **M1209 (K23) HYPE staking hedged with the HYPE perp.** Held data (kHYPE charts in `data/stake_hedge_20261223`,
   HL HYPE funding in `allvenue_funding`, rows before 2026-10-01): daily staking + funding received by the short −
   fees, 2025-01..2026-09, NW t against cash 1.13 bp/day. MDE80 1.49 bp/day at 400 days (deff 4) against an expected
   1.5: just decidable. Both legs sit on Hyperliquid, so its venue hazard is counted once for the whole book.
2. **M1210 (K06) Kraken-staked alts hedged with an HL short.** Held data (`staking_table.csv`, 26 assets, Kraken rates
   2026-01..09, + HL funding): coin-month net against cash, month-clustered. MDE80 1.57 bp/day.
3. **M1211 (K14) HIP-3 equity-perp funding against a stale weekend oracle.** One bounded fetch of HL `fundingHistory`
   for the xyz equity perps (probe P06: 24 hourly rows of xyz:TSLA on 2026-09-01): weekend minus weekday funding
   regressed on (perp − Friday close). MDE80 5.3 bp per weekend at 50 weekends.
4. **M1212 (K10) carry premium per unit of margin risk.** Held data (R810's inputs): R810's slope on carry scaled by
   its margin need. MDE80 1.59 bp/day against an expected 0.5, so a monitor unless it is pooled across pairs.
5. **M1213 (K05) points-season-end exit discount.** Bounded coins.llama.fi pulls around 10-15 season ends (probe P03:
   ezETH 2024-04-15..05-14): discount on days 0-14 net of gas and queue time value. MDE80 179 bp per event at 12
   events: only a large effect is detectable.

The two most original rows rank 7 and 8: M1214 (K07, the short-sale constraint) and M1188 (K24, impact-price funding
on thin books). Both come from the lab's own anomalies and need only held data plus one static fetch.

## 7. What was not done, and limits

- No candidate was tested; every size is an order of magnitude. No round, forecast or PREREG was written.
- The classification is a keyword classifier with five overrides; about 10% of rows sit in a debatable cell (§2).
- Base rates mix the lab's sequential refinement with the mechanism: carry lanes passed partly because they were
  refined in sequence on overlapping data. The rates rank cells; they are not probabilities of a new lane passing.
- Prior art: about 20 web searches; a "no study found" means none in those searches, not none in the literature.
- No EU ETP price history was obtained (BLOCK). The Pendle per-market history was not pulled.

## Sources

Prior-art pages (paraphrased; full list per candidate in the CSV): [LSD market dynamics, arXiv 2402.17748](https://arxiv.org/abs/2402.17748);
[Scharnowski, liquid staking basis (JFM 2024)](https://madoc.bib.uni-mannheim.de/68275/);
[He, Manela, Ross, Fundamentals of perpetual futures](https://arxiv.org/abs/2212.06888);
[Fed note on crypto ETP NAV premia](https://www.federalreserve.gov/econres/notes/feds-notes/crypto-etps-an-examination-of-liquidity-and-nav-premium-20250328.html);
[Binance research, weekend tokenized-stock price discovery](https://www.binance.com/en/research/analysis/stock-price-discovery-moves-on-chain);
[equity-perp oracles in closed hours, arXiv 2608.09188](https://arxiv.org/pdf/2608.09188);
[Ethena funding risk](https://docs.ethena.fi/solution-overview/risks/funding-risk);
[Ethena removes the sUSDe cooldown](https://defiprime.com/ethena-susde-zero-cooldown);
[Renzo ezETH depeg after the season end](https://www.theblock.co/news/ecosystems/2024-04-25-renzo-increases-airdrop-allocation-slightly-after-community-outrage-and-temporary-ezeth-depeg-290802);
[Pendle Academy on implied APY](https://docs.pendle.finance/pendle-academy/yield-trading-deep-dives/chapter-9-identifying-opportunities-to-long-short-yield);
[HLP returns in bursts (CoinGecko)](https://www.coingecko.com/learn/hyperliquid-hlp-vault-analysis);
[DOV auctions and the Friday problem (Paradigm)](https://www.paradigm.co/blog/paradigm-defi-options-vaults);
[Kaiko on ETF fixing windows](https://www.kaiko.com/resources/btc-etfs-impact-on-spot-market-structure);
[MiCA and stablecoin gateways, arXiv 2607.09514](https://arxiv.org/pdf/2607.09514);
[a staked-and-short HYPE position](https://www.ainvest.com/fr/news/insider-risk-short-selling-dynamics-defi-governance-integrity-market-manipulation-hyperliquid-hype-case-2512/).
Content was rephrased for compliance with licensing restrictions.
