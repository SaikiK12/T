# Edge table, round 2: the day's verdicts, seven new anomalies, 16 candidates (2026-12-23)

Kiro unit MENDELEEV2, wave 11, branch `kiro/w11-mendeleev2`. A mapping unit: no market test, no round, no forecast.
Second turn of the discovery loop opened by [round 1](edge_table_20261223.md) (MENDELEEV, PR #152). Files: the
script `scripts/edge_table.py` (34 overrides with reasons, two round-level overrides, the PARTIAL-as-half
sensitivity, the before/after delta of the day's rounds, the `probe2` command), the regenerated
[`research/discovery/edge_table.md`](../../research/discovery/edge_table.md), `edge_table.csv` and `edge_rounds.csv`,
the candidates `research/discovery/edge_candidates.csv` (new `round` column: K01-K24 round 1, K25-K40 round 2), the
probes `docs/reviews/edge_table_round2_20261223/probes.json`, 16 known-answer tests in `tests/test_edge_table.py`, the
guide section in [`docs/guides/DECOUVERTE.fr.md`](../guides/DECOUVERTE.fr.md). New method rows M1260-M1265, all
UNTESTED.

## Résumé pour le propriétaire

- **Ce que j'ai fait.** J'ai remis à jour le tableau « qui paie x où » avec les sept expériences terminées aujourd'hui
  (R872, R876, R884, R885, R893, R894, R895), corrigé les cases mal rangées, puis cherché pour chaque surprise du jour
  le mécanisme qui la rendrait normale. J'en tire 16 nouvelles pistes, toutes testables sur des données déjà publiques
  (avant le 2026-10-01). Aucune n'est testée ici.
- **Ce que la journée a changé.** Sur 258 expériences décidées, 39 réussissent (15 %). Les familles où quelqu'un paie
  pour une raison nommée réussissent 29 % du temps (29 sur 100). Les familles qui essaient de prédire le prix
  réussissent 12 % du temps (10 sur 81). L'écart reste net. Mais les deux familles les plus prometteuses du matin
  ont reculé :
  - le **staking couvert** passe de 2 réussites sur 3 (67 %) à 2 sur 4 (50 %) : un échec partiel, les petites
    cryptos stakées chez Kraken (R872) ;
  - la **prime du temps d'attente** passe de 1 sur 1 à 1 sur 2 (50 %) : le marché paie presque rien pour attendre la
    file de retrait de stETH (R885).

  La segmentation (Kraken face à la DeFi) reste la meilleure famille importante : 6 sur 19 (32 %).
- **La leçon principale.** Un payeur qu'on sait nommer ne suffit pas : il faut aussi qu'il ait peu de concurrents en
  face. Prenons le vendeur pressé de stETH : il existe, mais des millions de détenteurs d'ETH qui stakent de toute
  façon rachètent son stETH sans rien attendre. Son rabais tombe donc à 0,12 pb par jour d'attente. Même chose pour
  les petites cryptos stakées : les couvreurs se bousculent sur Hyperliquid, et le financement y est déjà baissé de
  2,26 pb par jour.
- **Les 6 meilleures pistes (enregistrées M1260-M1265)** :
  1. choisir dans le portage Kraken + Hyperliquid les petites cryptos dont Kraken est le seul vendeur à découvert
     réglementé dans l'UE : l'écart y était 4 fois plus dispersé en janvier 2026 ;
  2. la prime payée par les fans d'une plateforme qui achètent à levier son propre jeton (HYPE sur Hyperliquid,
     DYDX sur dYdX…) ;
  3. le portage inverse (long Hyperliquid, court Kraken) sur les cryptos stakées, là où les couvreurs font baisser
     le financement ;
  4. Bitstamp, une autre plateforme réglementée de l'UE avec 24 perpétuels, comme nouvelle copie du portage Kraken ;
  5. mesurer quelle part d'un rendement de staking vient d'inflation, qui est déjà dans le prix des perpétuels, et
     quelle part vient de vrais revenus ;
  6. staker des jetons qui versent de vrais revenus de frais (DYDX, GMX, AAVE, JUP) et couvrir leur prix sur
     Hyperliquid.
- **Ce que ça change pour toi : rien en argent réel.** La prochaine étape utile est de tester (1) et (3) : les
  données sont déjà dans le labo, il faut environ une heure chacun.
- **Limites.** Les tailles attendues sont des ordres de grandeur. Pour trois pistes, la puissance n'atteint 0,8 que
  si l'effet est proche de ce que j'attends (n° 4, n° 5, et l'effet de la volatilité K31). L'historique des
  perpétuels de Bitstamp n'est pas encore vérifié.

## 1. Updating the table

`python scripts/edge_table.py` (view `research/discovery/edge_table.md`). 624 methods, 394 rounds: PASS 39, PARTIAL 45,
FAIL 174, OPEN 136. Since round 1 (commit 8401d2772), six rounds entered: R894 FAIL, R876 FAIL, R885 FAIL, R872
PARTIAL, R895 FAIL, and the other session's R580 (OPEN). R884 and R893 were already in round 1.

### Cells checked, and the overrides

Every method that links one of the seven rounds was read against its lane's FINDINGS. Each override below is in
`OVERRIDES` or `ROUND_OVERRIDES` with its reason:

| Round | Keyword cell | Corrected cell | Why |
|---|---|---|---|
| R895 SHORTCON | segment x tradfi (M1214, "CME"), segment x DEX perps (M1215-M1217, "HL") | segment x CEX perps | the money is Kraken's perp gap; HL is the reference leg, CME only names a short venue |
| R885 WAITPRICE | credit, none, protocol, time x LSTs | time x LSTs (round override) | the verdict is T1-T4 on the price of waiting; M1213's label (R889) described 3 season ends and tested nothing; M1218/M1220/M1243 are liquidity for time, M1213 goes to forced x LSTs as round 1's K05 |
| R872 STAKEALTS | protocol, time x LSTs | protocol x LSTs (round override) | the payer is staking issuance; "unbond"/"lockup" name costs. T3 (M1223) is descriptive and its method row moves to protocol x DEX perps |
| R876 WINDDOWN | design, financing x DEX perps | forced x DEX perps | a governance wind-down is a delisting deadline; "oracle" fired first |
| R893 STAKEHEDGE | protocol x LSTs | protocol x CEX perps | H-STAKE is about Kraken's perp funding, not an LST |
| R894 INDEXGAP | design, financing x CEX perps, CEX spot, dated | design x CEX perps | the test is H-INDEX on Kraken's perp premium; "spot" is the reference G, "dated" the methodology dates |
| R884 YIELDTRI | forced, protocol x LSTs | protocol x LSTs | "liquidat" named S2's risk (M1198), not a payer |

Correction effect: the forced row loses R884's PASS by this correction (5/37 -> 4/36), then takes R876's FAIL (4/37). Its fall from 14% to 11% comes from the correction, not from a result.

### Base rates after the update

| Row: who pays | Decided | PASS | PARTIAL | FAIL | Rate | Jeffreys 95% | PARTIAL = 1/2 | Round 1 rate |
|---|---|---|---|---|---|---|---|---|
| Financing premium | 53 | 15 | 24 | 14 | 28% | 18-41% | 51% | 28% |
| Liquidity provision | 8 | 1 | 1 | 6 | 12% | 1-45% | 19% | 12% |
| Insurance and backstop | 16 | 1 | 1 | 14 | 6% | 1-26% | 9% | 6% |
| Forced flow | 37 | 4 | 4 | 29 | 11% | 4-24% | 16% | 14% |
| Rule and design artefact | 22 | 5 | 2 | 15 | 23% | 9-43% | 27% | 24% |
| Segmentation | 19 | 6 | 3 | 10 | 32% | 14-54% | 39% | 33% |
| Incentive programme | 1 | 0 | 0 | 1 | 0% | 0-85% | 0% | 0% |
| Protocol cash flow | 4 | 2 | 1 | 1 | 50% | 12-88% | 62% | 67% |
| Liquidity for time | 2 | 1 | 0 | 1 | 50% | 6-94% | 50% | 100% |
| Information and speed | 28 | 3 | 1 | 24 | 11% | 3-26% | 12% | 11% |
| Behavioural | 53 | 7 | 6 | 40 | 13% | 6-24% | 19% | 13% |
| Classic risk premia | 21 | 3 | 1 | 17 | 14% | 4-33% | 17% | 14% |
| Credit and depeg | 1 | 0 | 1 | 0 | 0% | 0-85% | 50% | 0% |
| No payer (multiplier, tool) | 46 | 3 | 8 | 35 | 7% | 2-16% | 15% | 7% |

Columns (full table in the view): CEX perps 20/140 (14%; half 21%), DEX perps 15/53 (28%; 42%), CEX spot 4/14 (29%),
LSTs 3/5 (60%; 70%), lending 1/3, options 1/21 (5%), tokenized stocks 4/23 (17%), vaults 0/7, TradFi 0/11.

### How the day's rounds moved each row

The view's delta table compares the table without the seven rounds ("before") and with them ("after"):

| Row | Day's rounds | Before | After | Change, strict | Change, PARTIAL = 1/2 |
|---|---|---|---|---|---|
| Protocol cash flow | R893 FAIL, R884 PASS, R872 PARTIAL | 1/1 | 2/4 | -50 pp (100% -> 50%) | -37.5 pp (100% -> 62%) |
| Liquidity for time | R885 FAIL | 1/1 | 1/2 | -50 pp | -50 pp |
| Segmentation | R895 FAIL | 6/18 | 6/19 | -1.8 pp | -2.2 pp |
| Rule and design | R894 FAIL | 5/21 | 5/22 | -1.1 pp | -1.3 pp |
| Forced flow | R876 FAIL | 4/36 | 4/37 | -0.3 pp | -0.5 pp |

Reading:
- **The thin rows regressed toward the mean.** Protocol and time were the round-1 rows with one to three decided
  rounds (67% and 100%), and the day's tests halved them. Jeffreys intervals of 12-88% and 6-94% said this could
  happen. Ranking by shrunk rates (10 pseudo-rounds toward 0.151) was the right call.
- **The named-payer regularity holds.** Financing, segmentation, design, protocol and time pass 29 of 100 decided
  rounds (29%; 44% with PARTIAL as half), against 10 of 81 (12%; 17%) for information and behaviour. Round 1 had
  29 of 96 and 10 of 81.
- **PARTIAL as half moves financing most** (28% -> 51%, 24 PARTIALs: carry lanes that pass a gate in one period and
  not in another). The same five rows lead under both rules; financing moves from fourth to second.

## 2. Abduction on the day's anomalies

Each line names the mechanism that would make the fact a matter of course, and the test that would falsify it.

| Surprising fact (source) | Mechanism that makes it unsurprising | Falsifying test |
|---|---|---|
| Kraken's thin coins deviate in both directions: a Kraken premium in 41% of months on coins with no other EU-regulated short, against 18% elsewhere; their cross-coin SD of D was 28.0 vs 6.9 bp/day in January (R895 P4) | **Isolation, not a short ban.** A captive clientele trades on a book that few arbitrageurs serve. The local net flow sets the price in whichever direction it runs. This is Makarov-Schoar's segmentation with slow-moving capital. H-SHORT predicted a one-sided discount and failed | K25: the absolute gap \|D\| is larger on only_k coins (t < 2 falsifies). K35: lagged Kraken positioning predicts the sign of D (t < 2 falsifies) |
| Hyperliquid funding on Kraken-staked coins sits 2.26 bp/day below the others, slope -0.69 per bp/day of yield (R872 T3). On Kraken, staked coins sit +2.65 bp/day above HL (R893, t 2.01, the wrong sign for H-STAKE) | **Hedging lands on the cheapest non-KYC deep venue**, not where the coin is staked. The yield passes into that venue's funding (pi 0.5-1.1). Map hypothesis: HL for alts and HYPE, Lighter for weETH (collateral, R884 S2), Binance for BNSOL/WBETH (Earn plus collateral) | K26: on yield-bearing coins, funding minus the cross-venue median on yield x venue. No venue with a yield-proportional depression falsifies it. The reverse KHL leg must net > 0 at 2x |
| Curve prices a day of waiting on stETH at about 0.12 bp (0.44%/yr, below the T-bill), while LRTs sat about 50 bp below redemption in thin pools (R885) | **Natural holders absorb the discount.** An ETH holder who stakes anyway buys discounted stETH and never needs to redeem, so its wait is priced near zero. LRTs have small holder bases, shallow pools and their own hazard (Kelp's rsETH bridge exploit, 2026-04-18), so depth and risk set their discount, not time | K37: the discount loads on log pool depth rather than on the wait. K29: the discounted LRT held as the staking leg gains per reset net of its hazard |
| Hedged staking passes on HYPE (1.77 bp/day at 2x, 87.5% of the gross from funding) but fails on Kraken-staked alts (-1.58) (R872) | **Issuance is a dilution transfer** that holders hedge by shorting, so funding embeds it. DYM, MINA and ATOM pay the most funding. HYPE's yield is small and fee-funded, and its longs are home-venue speculators who pay funding | K28: the funding slope on issuance yield is steeper than on fee yield (equal slopes falsify). K38: home-venue tokens carry a funding premium. K27: fee-yield tokens hedged on HL clear the hurdle |
| dYdX wind-down markets are dead books (190 of 194 with zero hourly volume before the vote; about 39 USD capacity) (R876) | **Selection.** Governance winds down markets because they are already dead. A forced-settlement edge needs live open interest at the deadline | K30: Hyperliquid's validator delistings (58 isDelisted perps, probe Q30) settle at the 1-hour TWAP oracle. A book-to-settlement gap net of costs ≤ 0, or capacity < 10k USD, falsifies |
| Next month's carry rises with realised variance, +0.55 bp/day per log unit (t 3.19) (R810) | Two readings. **(a) Design convexity**: with F = P + clamp(I - P, ±0.05%), funding is flat at I inside the band and moves one-for-one outside it, so mean funding moves with premium variance; Kraken's premium-only funding has no band. **(b) Limits to arbitrage**: margin-bound capital leaves after volatility | K31: the convexity term E[f(P)] - f(E[P]) removes the slope, and only on banded legs. K40: cross-venue dispersion widens on every venue pair. The two predict different venue patterns. M1212 (round 1) scales the carry by its margin need |
| HL's below-floor share rose from 17% (2024) to 47% (2026) | **(a) Composition**: HL listed coins whose only short instrument is the HL perp, which then trades below the oracle, as Kraken's thin coins do. **(b) Rotation**: delta-neutral hedgers moved to HL (M1119) | K33: shift-share of the 30 pp rise. A within-coin term under 20% falsifies rotation. A composition term unrelated to CEX perp availability falsifies short scarcity |

## 3. Sixteen round-2 candidates

Eligibility (brief): the row's updated rate is at least 20% (financing 28%, design 23%, segmentation 32%, protocol 50%,
time 50%), or the candidate comes from an anomaly above. K30 (forced, 11%) qualifies only through R876's anomaly.
All 16 are reachable by a French resident with Kraken EEA and DeFi access. Every MDE comes from
`lab.power.mde(sigma, n, deff)` (one-sided 5%, 80% power) in the candidate's unit and is at or below the expected
effect, so power is at least 0.8 if the effect is as expected. Score = prior x size / cost x access, with the prior
the mean of the row and column rates shrunk toward 0.151 (unchanged from round 1).

| Rank | Id | Candidate | Cell | Score | MDE80 (unit) | Expected | Eligible by | Probe | Row |
|---|---|---|---|---|---|---|---|---|---|
| 1 | K25 | Short-scarcity selector for CARRY_KHL: \|D\| on coins whose only EU-regulated short is Kraken's perp | segmentation x CEX perps | 0.302 | 4.81 bp/day of \|D\| | 6 | row 32% + R895 | Q25 | M1260 |
| 2 | K38 | Home-venue token funding premium (HYPE on HL, LIT, ASTER, DYDX) | financing x DEX perps | 0.262 | 1.62 bp/day | 2 | row 28% + R872 | Q38 | M1261 |
| 3 | K26 | Hedge-venue map and the reverse KHL leg on staked coins | protocol x DEX perps | 0.256 | 0.87 bp/day | 1.0 | row 50% + R872 T3 | Q26 | M1262 |
| 4 | K34 | Bitstamp's EU-regulated perps as the next CARRY_KHL instance | segmentation x CEX perps | 0.136 | 1.44 bp/day | 1.5 | row 32% | Q34 | M1263 |
| 5 | K28 | Issuance vs fee yield pass-through into perp funding | protocol x DEX perps | 0.128 | 0.61 slope | 0.7 | row 50% + R872 | Q28 | M1264 |
| 6 | K27 | Fee-yield token staking hedged on HL (DYDX, GMX, AAVE, JUP) | protocol x LSTs | 0.110 | 0.53 bp/day | 1.0 | row 50% + R872 | Q27 | M1265 |
| 7 | K32 | Hedged ETH lending when loopers push WETH supply above the staking yield | financing x lending | 0.102 | 0.43 bp/day | 0.5 | row 28% | Q32 | – |
| 8 | K35 | Positioning-signed KHL side (Kraken long/short accounts) | segmentation x CEX perps | 0.101 | 0.99 bp/day per sd | 2 | row 32% + R895 | Q35 | – |
| 9 | K40 | Arbitrage capital after volatile months (dispersion) | financing x CEX perps | 0.101 | 0.87 bp/day per log RV | 1.0 | row 28% + R810 | Q40 | – |
| 10 | K31 | Dead-zone convexity of the clamp formula | design x CEX perps | 0.087 | 0.30 bp/day per log RV | 0.3-0.55 | row 23% + R810 | Q31 | – |
| 11 | K33 | Shift-share of HL's below-floor rise | design x DEX perps | 0.070 | 5.1 pp | 15 | row 23% + below-floor | Q33 | – |
| 12 | K36 | R553's cell on Kraken: bids under redemption on JITOSOL/SOL, LSETH/ETH, METH/ETH | time x LSTs | 0.064 | 4.97 bp/fill | 10 | row 50% | Q36 | – |
| 13 | K39 | Bids under redemption on HL spot LSTs (kHYPE, stHYPE...) | time x LSTs | 0.064 | 4.97 bp/fill | 10 | row 50% | Q39 | – |
| 14 | K30 | Live-book delistings on HL: convergence to the TWAP settlement | forced x DEX perps | 0.038 | 52.7 bp/event | 60 | R876 anomaly | Q30 | – |
| 15 | K29 | Discount-aware LST leg for hedged staking | time x LSTs | 0.031 | 15.7 bp/reset | 25 | row 50% + R885 | Q29 | – |
| 16 | K37 | Depth, not time: LRT discounts on pool depth | time x LSTs | 0.020 | 13.6 bp per log depth | 20 | row 50% + R885 | Q37 | – |

Full fields (who pays, why, friction, data, test, falsifier, prior art URLs, dedupe ids) are in the CSV.

**Deduplication.** Checked against `registry/methods.csv` by keyword and against today's lanes:
- K25 and K35 differ from R895 (M1214-M1217 tested the signed D), R883 x_segment_v1 (EU-hours contrast), R862
  (unlock hedging) and THINMM's running R865 (M1227-M1229: quoting thin books, not selecting coins).
- K26 extends R893 (M1190-M1194) and R872 T3 (M1223) from a level to a trade.
- K27 and K38 extend M1209 (HYPE) and differ from M509 (LP tokens), M518 and M537 (buybacks).
- K28 has no precursor.
- K29 and K37 differ from M1220, M1241 and M1243 (redemption trades, wait-only term structure).
- K30 differs from R876 (dYdX), M060 (Binance notice short, the spot move) and the other session's listing lanes
  R516, R517 and R570 (births, not deaths).
- K31 and K40 are two readings of R810 next to M1212 and M1238.
- K32 is new (R752 was stablecoin lending).
- K33 complements M1119 and M1230.
- K34 is a new venue; the other session's OKX Europe queue (M484, M490, M501, M502) covers the other EEA perp venue.
- K36 and K39 move R553/R555's cell (BNSOL on Binance) to the owner's venues.
- OKX EEA X-Perps against HL was dropped as a duplicate of M502.

**Rejected before ranking (power rule).**
- Validator exit-queue spikes as hedge-demand shocks on ETH funding: four episodes only, MDE about 2.9 bp/day against
  an expected 1-2.
- LP in thin LRT pools: MDE 2.6 bp/day against 0.5.
- The Kraken EUR spot premium: Kraken's spot fees per leg exceed any premium a deep pair shows.

**Probes** (`docs/reviews/edge_table_round2_20261223/probes.json`; URL, UTC time, HTTP status, bytes, sha256, a
cutoff check). All 16 answered HTTP 200 on 2026-12-23 between 13:40:26 and 13:40:31 UTC. Every market request was bounded
before 2026-10-01 by its own parameters: HL fundingHistory 2026-09-01 (ATOM, PUMP, HYPE), coins.llama.fi rsETH
2026-04-10..05-09 and ezETH 2026-08, Kraken long-short 2026-09-01..03, Deribit ETH DVOL 2026-08-01. The other
bodies are static facts:
- 195 Kraken PF_ perps;
- dYdX unbonding 21 days;
- Cosmos Hub inflation 10%;
- 58 HL perps flagged isDelisted;
- the checksum of Binance's 2026-08 BTCUSDT funding file;
- an Aave risk-stewards post on the WETH rate (2026-08-27);
- 24 perps among Bitstamp's 278 markets;
- Kraken's JITOSOL/SOL, LSETH/ETH and METH/ETH pairs online, with fee tiers not published in AssetPairs;
- HL spot LSTs STHYPE, KHYPE, DHYPE, HWHYPE and MHYPE.

## 4. The top 6, registered UNTESTED (M1260-M1265)

1. **M1260 (K25).**
   - Test: coin-month |D| on `only_k` (x_shortcon_v1/treatment.csv), month FE, coin clusters, 2026-01..09; then
     R275's rule net 1x/2x/3x on only_k against the rest.
   - Falsified if the |D| gap t < 2, or if the only_k book does not beat the rest at 2x.
   - MDE80 4.81 bp/day of |D| against an expected 6.
2. **M1261 (K38).**
   - Test: home-venue funding minus (a) the same token on other venues and (b) the venue's median coin, 2025-01..2026-09.
   - Falsified if both are ≤ 0 or t < 2.
   - MDE80 1.62 against 2 bp/day.
3. **M1262 (K26).**
   - Test: the hedge-venue map, then the fixed-side long HL / short Kraken book on the Kraken-staked set, 2024-01..2026-09.
   - Falsified if no venue shows a yield-proportional depression, or if the book nets ≤ 0 at 2x.
   - MDE80 0.87 against 1.0 bp/day.
4. **M1263 (K34).**
   - Test: Bitstamp-minus-HL funding against Kraken-minus-HL on common coins; R275's rule net 1x/2x/3x.
   - Falsified if the absolute mean gap is < 1 bp/day, or if the rule nets ≤ 0 at 2x.
   - MDE80 1.44 against 1.5 bp/day, if the seen history covers at least 250 days. Otherwise it becomes a forward
     test, read on 2027-06-30.
5. **M1264 (K28).**
   - Test: HL funding offset on issuance and fee yields separately, coin-month, 2024-01..2026-09.
   - Falsified if the two slopes are equal (difference t < 2).
   - MDE80 0.61 against a slope gap of 0.7.
6. **M1265 (K27).**
   - Test: staking yield + HL funding to the short - costs - the lockup charged at the hurdle, pooled NW t against
     0.679 bp/day at 2x.
   - Falsified if the net is ≤ 0.679 or t < 1.96.
   - MDE80 0.53 against 1.0 bp/day.

## 5. Lessons for the guide

Added to `docs/guides/DECOUVERTE.fr.md` as « Ce que la journée du 23 décembre a appris »:
- **A payer you can name is not enough: its competitors must also be few.** The stETH seller is real, but natural
  holders absorb his discount (0.12 bp per wait-day). The Kraken-staked alt yield is real, but hedgers on HL already
  price it in (-2.26 bp/day). Forced exits on dYdX are real, but nobody is left in the book. The two passes of the day
  have few competitors: HYPE staked and hedged on its own venue, and CARRY_KHL, which needs both a Kraken EEA account
  and DeFi.
- **Each null narrows the search.**
  - R895 removed the short ban and left isolation.
  - R893's wrong sign showed where hedgers go.
  - R885 showed that waiting is priced at zero where natural holders exist.
  - R876 showed that a deadline needs a live book.
  - R894 removed the index and left the flow.

  Each one points to a test (K25, K26, K37, K30).

## 6. Not done, limits

- No candidate was tested; sizes are orders of magnitude. No round, forecast or PREREG was written.
- The power claims assume the stated sigma and design effect. K31's MDE equals its lower expected effect, so power is
  0.8 only if the convexity term explains at least 55% of R810's slope. K34's history depth on Bitstamp is unverified.
- Prior art: 10 web searches. "No study found" means none in those searches.
- The classifier still runs on keywords. I read the cells of the seven rounds and of the six new rows by hand, not
  the rest of the table.

## Sources

Pages paraphrased; per-candidate URLs are in the CSV.
- [Makarov and Schoar, Trading and arbitrage in cryptocurrency markets (JFE 2020)](http://eprints.lse.ac.uk/100409/1/Cryptocurrency_Markets_JFE_final_v4.pdf)
- [He, Manela, Ross, Fundamentals of perpetual futures](https://arxiv.org/abs/2212.06888)
- [Funding stays at 0.01% inside the clamp band (coincub)](https://coincub.com/blog/perpetual-futures-funding-rates-78-of-a-quarter-at-0-01/)
- [OKX funding formula revision](https://www.okx.com/en-gb/help/important-update-revision-of-the-funding-rate-formula-for-okx-perpetual)
- [Hyperliquid delisting settlement (docs)](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/delisting)
- [Hyperliquid's JELLY settlement (Blockworks)](https://blockworks.com/news/hyperliquid-decentralization-validator-put)
- [dYdX staking rewards paid from fees](https://docs.dydx.xyz/concepts/trading/rewards/staking-rewards)
- [Staking real yields after inflation (Streamflow)](https://streamflow.finance/blog/token-staking-report-2026)
- [ATOM rewards sold within a week (Cosmos forum)](https://forum.cosmos.network/t/atom-tokenomics-phase-1-outcomes/17146/1)
- [Aave Prime WETH utilization and loop demand](https://governance.aave.com/t/arfc-interest-rate-parameter-adjustments-on-prime-instance/20018)
- [Looping duration risk (Cork)](https://www.cork.tech/blog/duration-risk-in-defi)
- [LRT DEX vs redemption values](https://dev.to/frb_research/lrt-arbitrage-2026-eeth-ezeth-rseth-searcher-playbook-a5h)
- [LST exit liquidity and discounts](https://blockcircle.com/ko/blog/liquid-staking-exit-liquidity-discounts)
- [Kraken derivatives delistings (support)](https://support.kraken.com/hc/en-us/articles/7526425887508-Futures-contracts-trading-suspensions-delistings)

Content was rephrased for compliance with licensing restrictions.
