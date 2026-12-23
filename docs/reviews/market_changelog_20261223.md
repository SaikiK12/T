# The market's machinery, changed: a changelog for 2025-07..2026-12 and the new instances it opens (CHANGELOG, 2026-12-23)

## Résumé pour le propriétaire

**Ce qui a été fait.** Les idées s'usent ; une nouvelle occasion naît quand une règle du marché change (nouvelle
plateforme, nouvelle formule, nouveau produit, nouvelle file d'attente). J'ai donc dressé le registre de 50
changements de règles entre juillet 2025 et décembre 2026, chacun avec sa date, sa source (adresse, heure de lecture
et empreinte sha256 : 49 sources lues, 1 refusée), qui paie et pourquoi, le frein qui garde les concurrents dehors,
et si vous pouvez atteindre les deux côtés (résident français, Kraken EEE, DeFi, pas Binance). Aucun test de marché,
aucun argent réel.

**Ce qui est déjà couvert par le labo (24 changements sur 50).** Les marchés HIP-3 d'Hyperliquid, les perps sur
actions, Boros (fixer un taux de funding), les dates MiCA, les changements de formule de funding : le labo les a déjà
étudiés. Pas de doublon. 3 changements ne vous sont pas accessibles (Binance, Bitget, KuCoin). Un a été vérifié et
écarté : prêter de l'euro numérique (EURC) sur Aave rapporte 1,25 à 1,90 %/an, sous votre Livret A (1,70 % net
d'impôt, soit 2,48 % brut avant la flat tax de 31,4 %).

**Les cinq pistes nouvelles, classées** (enregistrées comme idées NON TESTÉES, M1241 à M1245) :
1. **La file de sortie d'Ethereum (M1241).** Quand beaucoup de gens veulent récupérer leur ETH « staké », il faut
   attendre (jusqu'à 46 jours en septembre 2025, 25 jours aujourd'hui). Les impatients revendent leur stETH sous sa
   valeur (30 à 60 pb de décote en juillet 2025). Le patient achète la décote, fait la file, récupère 1 ETH par stETH,
   et couvre le prix de l'ETH par une vente à découvert (perp). Vous atteignez les deux côtés. Mais il n'y a eu que 4
   épisodes avant octobre 2026 : un test sur le passé ne tranche pas ; il faut une surveillance en direct.
2. **Les perps xStocks de Kraken (M1242).** Kraken a listé 14 perps sur actions tokenisées avant octobre 2026. Les
   acheteurs à levier paient un funding ; on peut le toucher en vendant le perp et en gardant la même action tokenisée
   sur Kraken, sur un seul compte régulé. À vérifier d'abord : que ces perps soient ouverts aux résidents de l'EEE. Le
   test sur le passé ne voit qu'un gain d'au moins 4,4 pb/jour.
3. **Les fermetures de marchés de dYdX (M1245).** dYdX ferme des marchés par vote (24 votes, au moins 186 marchés
   avant octobre 2026). Chaque position est soldée au prix de l'oracle, connu d'avance, alors que le carnet se vide.
   Test sur le passé possible ; il détecte un écart d'environ 15 pb par marché, quand l'aller-retour coûte 19 pb.
4. **Ce que rapportent vraiment les saisons de points (M1244).** 19 plateformes paient leurs traders en points,
   convertis plus tard en jetons (Lighter : 25 % de son jeton pour 12,5 millions de points). Mesurer ce que les saisons
   passées ont payé par dollar de frais dirait si « farmer » couvert vaut un vrai test.
5. **Le prix de l'attente (M1243).** Plusieurs dollars et jetons à rendement imposent un délai de sortie (sUSDe : de
   7 jours à 1-7 jours le 13 mars 2026, puis zéro le 26 novembre ; USDf : 7 jours ; kHYPE : 7 jours). La décote devrait
   suivre la durée d'attente ; un écart au-delà de ce prix est une occasion ou un risque de crédit.

**Ce que ça change pour vous.** Rien à faire aujourd'hui. La piste n° 1 est la plus prometteuse et la moins chère à
vérifier ; la n° 2 demande d'abord une réponse de Kraken sur l'éligibilité. Je propose aussi que le radar
hebdomadaire enregistre désormais ces changements tout seul (section 6) : le radar devient le générateur d'idées.

## 1. What this is and how it was built
- **Question.** Which changes to the market's machinery between 2025-07-01 and 2026-12-23 open a fresh instance of a
  known mechanism that the lab does not yet cover, and that the owner can reach on both sides?
- **Why changes.** DESIGNCAUSAL (`docs/reviews/design_causal_20261222.md`) showed that a funding-design change takes
  full effect at the first settlement and that venues announce changes 5-11 days ahead; carry results keep about 18%
  of their in-sample level and the real carry book's net halves in about 6.1 months. A change is where a new instance
  starts before competitors arrive.
- **Sources.** Web search, then a live read of each source: official docs, venue announcement APIs (the radar's
  `research/discovery/radar/announce.json`, 106 items from 2026-10-24), Binance's CMS detail API (its article pages
  answer 202 to scripts), dYdX governance REST, the Kraken Futures instruments API (a contract spec), AMF/ESMA pages,
  governance forums, press releases and news copies when the primary host blocked this machine (CME 403, BusinessWire
  timeout). Every source has its URL, UTC fetch time, HTTP status, size and sha256 in
  `research/discovery/changelog_20261223.csv` and `research/discovery/changelog_20261223_fetch.json`.
- **Data rule.** No venue market series was read. Two series feed the power counts only: the Ethereum exit-queue
  history (validatorqueue, a network-state series, sha256 `7899bece…`, cut to the 1,218 rows before 2026-10-01 in
  memory, since the file has no end-date parameter) and dYdX governance proposals (static facts). No discount,
  funding or P&L statistic was computed, so the seen-data tests below remain clean of outcome peeking by this unit.
- **Code.** `scripts/market_changelog.py` (`fetch` hashes the sources, `check` validates the CSV against the taxonomy
  and the registry, `power` writes `research/discovery/changelog_20261223_power.json`), with 12 known-answer tests in
  `tests/test_market_changelog.py`.

## 2. The changelog in numbers
50 changes. Mechanism classes (MENDELEEV's taxonomy; a change can carry two): rule artefact 15, segmentation 13,
financing 8, liquidity-for-time 7, incentive 7, forced flow 6, protocol cash flow 4, collateral transformation 4,
insurance 2, credit and depeg 2. Coverage: covered 24, partial 7, new 15, unreachable 3, checked-no 1.

| Family | Rows | Main facts (date, source in the CSV) |
|---|---|---|
| New perp venues and modes | C05, C06, C09, C10, C11, C49, C50 | HIP-3 live 2025-10-13 (500k HYPE stake, deployer sets oracle, funding multiplier and OI caps, 2x fees); growth mode -90% fees 2025-11-19; 3x fee hike on some HIP-3 assets 2026-08; Boros funding futures 2025-08-06, spread markets 2026-10-15; Kraken equity perps 2026-09-03 and a pre-IPO perp 2026-06-15 |
| Funding, index, mark, clamp, fees | C15, C22, C31, C34-C37, C45 | Binance values WBETH/BNSOL at the staking ratio from 2025-10-11; Binance off-hours funding rule for TradFi perps 2026-12-03; Bitget per-contract interval moves; DESIGNCAUSAL E2/E4/E7/E8; Lighter Standard accounts at 0/0 |
| Collateral | C14, C23, C24, C33 | Binance USDe/wBETH/BNSOL depeg 2025-10-10 21:36-22:16 UTC; bStocks as Binance collateral from 2026-10-28; Bitget stock tokens as margin 2026-12-22 |
| Yield dollars | C16-C18 | sUSDe cooldown 7 days to dynamic 1-7 days on 2026-03-13, to zero on 2026-11-26; USDf 7-day redemption with KYC |
| LSTs and queues | C01-C04 | kHYPE 2025-07-15 (7-day HYPE unstake); Ethereum exit queue 744k ETH on 2025-07-26, 2.67M ETH and 46 days in 2025-09, 1.40M ETH and 25.5 days on 2026-12-23 |
| MiCA | C39, C40, C47 | French PSAN transition ended 2026-07-01 (AMF); ESMA wind-down statement; EURC lending below the Livret A |
| Tokenized stocks and hours | C19-C21, C25, C26 | Kraken xStocks perps from 2025-12-17 (GLDx, QQQx, SPYx; seven single names 2026-02-06; 14 before the cut); xStocks spot 24/5 on Kraken; Binance, KuCoin, Lighter equity and index perps |
| Incentives | C07, C08, C41-C44 | Hyperliquid aligned quote assets (20% lower taker fees, 50% better maker rebates); Lighter LIT 2025-12-30 (25% of supply for 12.5M points); Aster stages; 19 perp DEX programmes on 2026-12-17 |
| Forced flow and liquidation | C12, C13, C27-C30, C48 | Hyperliquid ADL closed about $2.1B in 12 minutes on 2025-10-10; dYdX wind-downs to FINAL_SETTLEMENT at the oracle; dYdX 405 pauses permissionless listings; Stream/Elixir/Balancer losses |
| Segmentation by time | C38 | CME crypto futures and options trade 24/7 from 2026-05-29 16:00 CT |

## 3. What the lab already covers
HIP-3 design gaps and listing phases (M558, M559; R516, R517), stock-perp funding carry (M530 with R475/R476, M493
with R436, M501), cross-venue tokenized-RWA carry (M449), weekend and closure effects (M321, M447, M515, M520, M524,
M525), Boros locks (M480 with R412/R413), MiCA dates (M1187 with R883), stablecoin lending (M1052, R752 FAIL), wrapper
dislocation bids on Binance (M933; R553/R555 for BNSOL), ADL as a one-leg hazard (M485, M177), LIT buybacks (M537),
funding-formula changes (DESIGNCAUSAL), hack hazard (VENUEHAZ2). Per the orchestrator, the TradFi fund-discount cell
(`docs/methods/fund_discounts.md`, other session: funds whose redemption is suspended) is theirs; M1241 and M1243
differ because the redemption is live and the protocol's queue is the dated force that closes the discount.

## 4. New instances the lab does not cover, ranked
Score = prior x size x access / test cost, each 1-3 (judgement, stated so a reader can disagree).

| Rank | Id | Rows | Mechanism | Payer, and why they keep paying | Friction | Reach | Prior | Size | Access | Cost | Score |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | M1241 | C02-C04 | liquidity-for-time | loopers and holders who need ETH now; the churn cap makes instant exit scarce exactly when loops unwind | queue time, gas, queue uncertainty | both | 2 | 2.5 | 3 | 1 | 15 |
| 2 | M1242 | C19 | financing | leveraged longs in US stocks via 24/7 perps; the hedge needs tokenized-stock inventory | spot 24/5, spot fees, two legs of capital | both if EEA eligibility holds | 2.5 | 2 | 2 | 1 | 10 |
| 3 | M1245 | C27-C29 | forced flow | holders forced out at a known price while makers leave | 3-4 day window, thin books | both | 2 | 1.5 | 3 | 1 | 9 |
| 4 | M1244 | C41-C44 | incentive | token holders through dilution, buying volume and margin | unknown points-to-token rate, sybil filters, post-TGE price | both | 1.5 | 2.5 | 3 | 2 | 5.6 |
| 5 | M1243 | C01, C16-C18 | liquidity-for-time; credit and depeg | holders who exit on a DEX instead of waiting | cooldowns, KYC (USDf), no MiCA status (USDe, USDf) | both via DeFi | 2 | 1.5 | 2.5 | 2 | 3.8 |

Not registered (no new id):
- **C38 CME 24/7.** It closes a time segmentation rather than opening one. It is a free natural experiment for the
  existing CME-closed cells (M321, M447, M198): their effects on crypto should vanish after 2026-05-29. Seen data
  covers 2026-05-29..09-30.
- **C10, C11 (HIP-3 growth mode and the 3x fee hike), C07, C08 (aligned quote assets).** Cost inputs for M515, M520
  and M530. The radar should treat them as cost or kill signals.
- **C22 (Binance off-hours funding), C23-C25 (tokenized stocks as collateral, KuCoin index perps).** Out of reach.
- **C50 (Kraken pre-IPO perp).** One-sided: there is no hedgeable underlying.
- **C30 (dYdX 405).** Fewer listing-phase instances on dYdX (the R516 family).

## 5. The top five: cheapest decisive test and power
Hurdles: cash 1.13 bp/day (3-month T-bill, USD); for the owner in EUR, the Livret A pays 1.70%/yr tax-free, which a
taxed strategy must beat at 2.48%/yr before the 31.4% flat tax (0.68 bp/day). Costs below are stated at 1x, 2x and
3x. Fee levels marked "not re-read" come from memory or older lab files and must be checked before a freeze. Power
uses `lab.power.mde` (one-sided 5%, power 80%, so MDE = 2.4865 sigma / sqrt(n)); every sigma is an assumption with
its basis in `research/discovery/changelog_20261223_power.json`.

**M1241, stETH exit-queue discount (rank 1).**
- *Test on seen data:* each day with predicted wait W = exit queue / churn of at least 5 days, buy stETH at the DEX
  price and redeem after the realised Lido wait. P&L = discount + funding the ETH short receives - costs, against W
  times the hurdle. Cluster by episode. Read the realised wait against the prediction.
- *Costs per round trip:* Curve swap 1 bp (pool fee not re-read) + Hyperliquid hedge 4.5 bp per side + gas for request
  and claim (about 13 bp on $2,300 if gas is $3; `data/gas_costs` not read). 1x = 23 bp, 2x = 46, 3x = 69 at the
  owner's smallest stake; over a 20-day wait that is 1.15, 2.3 and 3.45 bp/day. Staking rewards are assumed to stop
  once the request is made (to verify in the Lido docs).
- *Power:* 4 episodes before the cut (2024-01-05; 2025-07-20..12-30, 161 days, max 46.4; 2026-04-25..05-06, max 9.2;
  2026-06-20..21), 176 hot days. MDE80 2.49 bp/day at sigma 2 bp/day. A seen-data read is descriptive, so freeze it as a
  forward monitor on the live queue (1.40M ETH on 2026-12-23).
- *Falsifier:* discount/W below hurdle + costs on 80% of hot days, or realised waits more than 50% over the prediction.

**M1242, Kraken xStocks perps against xStocks spot (rank 2).**
- *First, a gate that costs nothing:* ask Kraken support whether PF_*XUSD perps are open to French residents under
  Kraken's MiFID entity. The learn page says "including Europe", which is not the same as EEA eligibility.
- *Test on seen data:* M530's rule (short the highest trailing 28-day funding names weekly, hold the xStock) on 34
  weeks, 2026-02-06..2026-09-30. The GLDx, QQQx and SPYx trio starts 2025-12-17.
- *Costs per round trip:* spot 2 x 25-40 bp (Kraken Pro maker/taker, not re-read) + perp 2 x 18 bp (R510 measured) =
  86-116 bp at 1x, 172-232 at 2x, 258-348 at 3x. At 15%/yr funding (4.1 bp/day), the 1x round trip takes 21-28 days to
  recoup, so the weekly rule must hold names longer than R475 did.
- *Power:* MDE80 0.307%/week = 4.39 bp/day at R475's weekly sd 0.72%. Only a large carry is decidable on seen data.
- *Falsifier:* net carry (funding - costs - bill) at or below zero at 2x costs, or no EEA eligibility.

**M1245, dYdX governance wind-downs (rank 3).**
- *Test on seen data:* event study of mark minus oracle and of funding from proposal submission to FINAL_SETTLEMENT,
  per market, against matched markets that were not wound down. Data: dYdX indexer (free), rows before 2026-10-01.
- *Costs per round trip:* dYdX taker 5 bp + Hyperliquid hedge 4.5 bp, per side (dYdX fee not re-read): 19, 38 and
  57 bp at 1x, 2x and 3x.
- *Power:* 24 passed proposals naming at least 186 markets (voting ends 2025-02-18..2026-09-04). MDE80 14.6 bp per
  market and 40.6 bp with proposal clusters, at sd 80 bp assumed. That is close to the 1x cost, so the test separates
  "nothing" from "about the cost", not small edges.
- *Falsifier:* no faster convergence to the oracle than in matched markets, or a net below 2x costs.

**M1244, realised points-season yield (rank 4).**
- *Test on seen data:* about 10 completed seasons with public totals (Hyperliquid S1, Lighter S1-S2, Aster stages and
  others with a token before the cut). The outcome is log(reward value at TGE + 30 days / (fees + hedge cost)). As a
  scale example (unverified), Lighter's 25% of supply at the $27.3B FDV CoinGecko showed at listing implies about $546
  a point.
- *Costs of a delta-neutral farm per $1M of volume:* Lighter Standard 0 fees + Hyperliquid hedge 4.5 bp: $450, $900
  and $1,350 at 1x, 2x and 3x, before the funding gap and the margin held at the hurdle.
- *Power:* MDE80 0.79 log units (a ratio of 2.2x) at sd 1.0. It decides only whether farms paid more than about twice
  their cost.
- *Falsifier:* a pooled lower bound of the ratio below 1.

**M1243, the price of waiting (rank 5).**
- *Test on seen data:* a difference in differences of the sUSDe discount to NAV, 90 days each side of 2026-03-13, with
  the USDe/USDC peg as control. Then pool the cross-section (stETH, kHYPE, sUSDe, USDf) and regress discount on wait.
- *Costs:* as M1241 per asset.
- *Power:* MDE80 17.2 bp two-sided at sd 10 bp and AR(1) 0.9 (design effect 17), against an expected 8 bp (5%/yr times
  a 6-day cut). The single-asset test is underpowered; pool the assets and add the 2026-11-26 removal as a forward
  event.
- *Falsifier:* a pooled slope that is not positive.

## 6. Proposal: the radar records machinery changes (spec only)
The weekly radar (`scripts/radar.py`, `scripts/radar_announce.py`, workflow `kiro-radar.yml`) already hashes 14 of 16
venues' announcements and docs. Extend it so that every change lands as a row of an append-only
`research/discovery/changelog.csv` with this file's 19 columns plus `first_seen_utc` and `auto` (1 when classified by
rule, 0 after a human edit):
- **New categories** for `classify()`: collateral (collateral, haircut, margin asset, bStocks, tokenized securities),
  incentive (points, season, airdrop, rebate, builder code, referral), buyback (buyback, burn, revenue share, fee
  switch), liquidation_adl (auto-deleverag, ADL, insurance fund), tokenized_stock (xStocks, stock token, RWA, trading
  hours, off-hours), delisting_forced (wind down, final settlement), yield_dollar and lst_lrt (cooldown, unstake,
  withdrawal queue, redemption).
- **New sources** (static facts or contract specs, at most 1 request a second per host, sha256 per page):
  - the Ethereum exit queue: validatorqueue `historical_data.json` on GitHub, plus an alarm when exit_wait reaches
    5 days (the M1241 trigger);
  - the Kraken Futures instruments API: a diff of symbols, openingDate and category gives new xStocks, Equities and
    Pre-IPO perps (the M1242 universe);
  - dYdX governance REST, already read: tag "Wind down" titles with their voting end (the M1245 trigger);
  - Hyperliquid's perp-dex list (info type `perpDexs`, to verify) and docs pages (HIP-3, aligned quote assets, fees);
  - docs pages for Ethena (cooldown), Falcon (redemptions), Kinetiq (unstaking) and Lido (withdrawals): any change is a
    row and an M1243 event;
  - Discourse `latest.json` of governance.aave.com, research.lido.fi and dydx.forum, classified by title;
  - DefiLlama `api.llama.fi/protocols` (new derivatives, liquid-staking and basis-trading protocols by `listedAt`) and
    `api.llama.fi/hacks` (a hazard row);
  - CoinGecko's free `derivatives/exchanges/list` and `exchanges/list` (new venues by diff);
  - regulators: the ESMA interim MiCA register and the AMF news feed.
- **Each row** gets its mechanism class from a keyword map. Its coverage comes from `python -m lab find`.
- **Alarms** go to `research/discovery/radar/alarms.json` when a row touches a live lane's legs (CARRY_KHL, R620) or a
  candidate trigger (M1241-M1245).
- **Guard:** as in `radar_announce.py`, no funding, price or book series is read. Counts and specs only.

## 7. What I did not check
- 15 rows rest on one secondary source each (news, research blogs, trackers, a dashboard): C01-C04, C06, C08, C11,
  C13, C16, C17, C38, C41, C42, C44 and C47. Their exact days are marked in `date_basis`.
- C42 (airdrops.io) answered 403: that fact rests on the search snippet only.
- The EEA eligibility of Kraken's xStocks perps is not verified.
- No fee was re-read today except where a hashed page states it. The dYdX, Curve and Kraken spot fee levels above are
  assumptions.
- Lido's rule that rewards stop at the request is not re-read.
- No DEX depth was measured. Capacity at the discounts above is unknown.
- MENDELEEV's base rates were not available when the priors were set. The 1-3 priors are judgement and should be
  replaced by its row and column rates.
