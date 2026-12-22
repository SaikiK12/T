# How often perp-DEX house vaults and LP pools drain, measured on pool-years (2026-12-22)

**Résumé pour le propriétaire.** Sur 58 pool-années de coffres et pools LP de DEX perpétuels au-dessus de 10 M$
(2021 → 2026-11-10), on compte 7 pertes d'au moins 5 % pour les déposants : 12 % par an (intervalle 90 % : 6-23 %).
Les grosses pertes (≥ 20 %) arrivent environ 3 % par an ; une seule (Ostium, -36 %) n'a pas été remboursée. Une faillite
de plateforme arrive environ 5 % par an (2-11 %) et coûte presque tout quand personne ne rembourse (Drift 2026 : 1 %
récupéré). Une fois ce risque payé, HLP ou LLP rapportent environ 0,7-0,9 pb/jour de plus que le T-bill (au lieu de
1,9), soit environ 50-60 € par an sur 2 000 € et 1 500-1 700 € sur 50 000 €. Le signe n'est pas acquis : aux bornes
hautes du risque, le gain devient négatif. Une perte d'au moins 20 % arrive environ 1 année sur 23 et la perte
1-sur-100 est le dépôt entier. **Recommandation : au plus 20 % de la mise sur une seule plateforme, ou 40 % répartis
moitié HLP, moitié LLP.** Un arrêt sur drawdown ne protège pas : les vidages prennent de quelques minutes à un jour.
Seule la taille du dépôt protège.

VAULTHAZARD unit, branch `kiro/w2-vaults`. A descriptive risk estimate: no lane is registered and ids R821-R839,
M1121-M1139 and F360-F379 are unused. It answers the open question of `docs/reviews/vaults_repro_20261222.md` §4,
whose 1-in-20 loss was 0.5% or 38-50% depending on an assumed hazard.
Code: `scripts/vault_hazard.py` (`fetch`, `fit`), with tests in `tests/test_vault_hazard.py` (13 known-answer tests).
Outputs: `docs/reviews/vault_hazard_20261222/*.csv`, `summary.json` and `run_log.txt`. Data:
`data/vault_hazard_20261222/` (13 MB, pool link), with provenance in `docs/provenance/vault_hazard_20261222.json`.
**The cut:** every TVL point and hallmark at or after 2026-11-11 00:00 UTC was dropped in memory before writing
(R446/R447 score from 11-11). No current TVL, APR or token balance was saved or printed.

## 1. Denominator: pool-years (`denominator.csv`, `pool_years_by_year.csv`)
- DefiLlama's list (9,322 protocols) gave 507 candidates: all 483 'Derivatives' protocols plus named vault and pool
  products. All 507 TVL histories were fetched at 1 request a second, without errors. 221 held at least $1M at some
  point since 2021; this unit read each design and classed it as:
  **house vault** (HLP, Lighter LLP); **pool**, 60 LP or leverage pools that are the traders' counterparty (GLP/GM/GLV,
  JLP, Gains, MUX, Ostium, Level, KiloEx, Synthetix, HMX, Reya, Parcl and others); **venue**, 34 order books or margin
  venues (dYdX, Drift, Mango, Vertex...), for the venue line only; **excluded**, 125 others (synthetics, options, rate
  swaps, leveraged tokens, or not read in time).
- A point covers the time to the next one, capped at 7 days, so holes do not count. Before HLP's DefiLlama history
  (2024-12-01), HLP's own account value is used (allTime, 14-day steps, cap 15 days).
- **Pools and vaults at or above $10M: 44 pools, 58.2 pool-years.** At or above $1M: 62 pools, 107.2 pool-years.
  - By year (≥ $10M, measured): 2021 1.6, 2022 3.1, 2023 7.3, 2024 17.6, 2025 17.4, 2026 to 11-10 9.5.
  - Largest contributors: Synthetix v2 4.2, Gains 4.1, GMX v1 3.9, MUX 3.3, GMX v2 3.3, HLP 2.9, JLP 2.8.
- **One assumption:** DefiLlama's LLP history starts on 2026-10-21. LLP is counted from its first share price
  (2025-01-17), assuming it held at least $10M: +1.76 pool-years and LLP's three drains (§2). Without LLP: 4 drains
  in 56.4 pool-years, 7.1% a year.
- Venue-years (all classified protocols, the maximum per parent so GMX v1/v2/Solana count once): 86.8 at ≥ $10M,
  158.7 at ≥ $1M (plain sums 100.8 and 177.6).

## 2. Numerator: drains (`events.csv`)
A drain is a loss to depositors of at least 5% of the pool within 7 days. Sources: every DefiLlama hack-list entry
of 2021-01-01..2026-11-10 on a classified protocol (22 entries, `data/vaults_20261222/llama_hacks.json`, fetched
2026-12-22; loss fraction = amount / the pool's TVL the day before), LLP's 7-day share-price screen (Lighter API,
daily) and HLP's 14-day steps.

**Drains and withdrawals are separated.** HLP has 80 steps at or above $10M; in 31 of them the account value fell
by 5% or more (as much as −44.9%) while the share return stayed between −4.4% and +1.7%. All 31 are withdrawals, and HLP
has no drain step (`hlp_withdrawal_screen.csv`). Unhedged pools (JLP, GM, MLP) lose value with their assets, a market
move. Hedged (`hedged_screen.csv`), GM ETH-USDC never lost 5% in 7 days (worst −1.7%); JLP did once, −5.4% on
2024-03-07..13: a hedge residual with no exploit or bad debt listed (cause not identified), so not counted.

| Date | Pool | Cause | Loss at the event | After recoveries | Made whole? (source) |
|---|---|---|---|---|---|
| 2023-12-27 | Levana LP ($12.5M) | stale oracle, spread over 13 days | 8.8% | 8.8% | not known (hack list) |
| 2025-02-26 | Lighter LLP | loss in the late-February sell-off (market making, liquidations) | 6.3% | 6.3% | no; recovered from later earnings |
| 2025-03-05 | Lighter LLP | crash days 03-03..05 | 8.9% | 8.9% | no; under water 82 days |
| 2025-04-14 | KiloEx ($43M) | oracle manipulation | 17.4% | 1.7% | 90% returned (hack list) |
| 2025-07-09 | GMX v1 GLP ($56M) | exploit (reentrancy) | 74.8% | 0 | yes: $44M distributed as GLV, $2M from the treasury ([The Block](https://www.theblock.co/news/ecosystems/2025-08-14-gmx-44-million-compensation-plan-366890), [GMX gov](https://gov.gmx.io/t/glp-distribution-plan-of-action/4703); snippets) |
| 2025-10-11 | Lighter LLP | 10-10 crash, backstop liquidations | 5.3% | 5.3% | no; under water 118 days |
| 2026-07-15 | Ostium OLP ($64M) | exploit (oracle signing key) | 37.2% | 36.2% | partly: 650k USDC recovered, losses ≤ 1,000 USDC paid in full, larger ones pro rata with no guarantee ([Ostium terms](https://docs.ostium.com/legal/olp-recovery-plan-terms), fetched 12-22) |

- **The ≥ $1M tier adds three drains:** Typus TLP ($3.7M, 92.5%, oracle), FutureSwap ($1.2M, 23%, flash-loan
  governance vote) and Wasabi ($8.6M, 63.7%, deployer key).
- **Not drains:** GMX v1 2022 (0.1%), Level 2023 (referral rewards, pool not hit), dYdX v3 2023 (insurance fund
  paid), RISEx 2026 (4.0%, compensated), Arcus 2026-11-10 (3.4%, returned), FlashTrade (1.2%). **HLP JELLY
  (2025-03-26)** netted +0.35% for the step after validators delisted the market: a near miss saved by governance.
- **Venue failures (≥ $10M):** Drift 2022 (bad debt, shortfall covered; hack list); Mango 2022 (attacker returned
  $67M, DAO voted 42M USDC for depositors, [Daily Hodl](https://dailyhodl.com/2022/10/21/mango-dao-unanimously-approves-42000000-reimbursement-proposal/);
  pro-rata rate not verified); Drift 2026-04-01 (96% of TVL, about 1% recovered by 12-15,
  [CryptoSlate](https://cryptoslate.com/drifts-comeback-fails-as-victims-of-its-285-million-hack-face-one-cent-on-the-dollar/),
  fetched 12-22); AFX 2026-07-22 (bridge keys, 100%, outcome not known,
  [Crypto Briefing](https://cryptobriefing.com/afx-trade-exploiter-white-hat-deal/)). Cypher 2023 (69%) is in the
  ≥ $1M tier.
- **CEX literature** (no denominator here; FTX not modelled): [Moore and Christin 2013](https://www.andrew.cmu.edu/user/nicolasc/publications/MC-FC13.pdf)
  found 18 of 40 Bitcoin exchanges closed within about three years, often wiping out balances;
  [Moore, Christin and Szurdi 2018](https://tylermoore.utulsa.edu/toit17.pdf) found 38 of 80 (2010-2015) closed, and
  a breach raised the odds of closing that quarter 13 times.

## 3. Hazard and severity (`hazard.csv`, `severity.csv`; Garwood exact Poisson, 90%)
| Line, tier | Events | Exposure (years) | Rate a year | 90% interval |
|---|---|---|---|---|
| Pool drains, ≥ $10M | 7 | 58.2 | **12.0%** | 5.6-22.6% |
| of which large (≥ 20% at the event) | 2 | 58.2 | 3.4% | 0.6-10.8% |
| of which large after recoveries (Ostium) | 1 | 58.2 | 1.7% | 0.1-8.1% |
| by cause: liquidation cascade (all LLP) / exploit / oracle | 3 / 2 / 2 | 58.2 | 5.2% / 3.4% / 3.4% | 1.4-13.3% / 0.6-10.8% / 0.6-10.8% |
| Pool drains, ≥ $1M | 10 | 107.2 | 9.3% | 5.1-15.8% |
| of which large | 5 | 107.2 | 4.7% | 1.8-9.8% |
| Venue failure, ≥ $10M | 4 | 86.8 | **4.6%** | 1.6-10.5% |
| Venue failure, ≥ $1M | 5 | 158.7 | 3.1% | 1.2-6.6% |

- **Drain severity after recoveries (7 drains):** mean 9.6% (bootstrap 90% of the mean 3.8-18.0%), median 6.3%,
  maximum 36.2%. At the event, before recoveries, the mean is 22.7% (9.3-39.1%) and the maximum 74.8%.
- **Venue-failure severity after recoveries:** 0, 0, 0.95 and 1.0 (mean 0.49).
- **Shape:** small crash-day losses of 5-9% that later earnings repaid, and rarer exploits of 17-75% repaid only when
  the attacker returned the funds (KiloEx, GMX v1); Ostium's 37% was not.

## 4. What a deposit keeps (`options.csv`; 200,000 simulated years, seed 20261222)
- **Method.** Each year draws a hazard from Gamma(k + 0.5, exposure), a Poisson count and severities from the
  empirical list; the loss is 1 − Π(1 − s), compounded with the venue line drawn the same way. Yields: the 2026-to-11-10
  in-sample excess over the T-bill (vaults review `summary.csv`), HLP 1.84 and LLP 1.97 bp/day; T-bill 1.04 bp/day
  (`lab.tbill.daily_from_discount`); fixed costs 12 € a year on 2k and 60 € on 50k (vaults review).
- Under the pooled hazard HLP-only and LLP-only share one loss distribution; only their yields differ. Fully
  correlated drains make the half-and-half book a single vault.

| Option (losses after recoveries) | Expected loss | P(loss ≥ 20%) a year | 1-in-20 | 1-in-100 | Net excess, bp/day 2k / 50k | € a year over cash, 2k / 50k | € a year with the T-bill, 2k / 50k |
|---|---|---|---|---|---|---|---|
| HLP only | 3.66%/yr (1.00 bp/day) | 4.3% | 8.9% | 100% | 0.68 / 0.81 | 49 / 1,472 | 125 / 3,374 |
| LLP only | same | 4.3% | 8.9% | 100% | 0.81 / 0.94 | 59 / 1,708 | 135 / 3,610 |
| Half and half, independent | 3.72% | 5.6% | **47.5%** | 50% | 0.72 / 0.86 | 53 / 1,561 | 129 / 3,463 |
| Half and half, fully correlated | 3.66% | 4.3% | 8.9% | 100% | 0.74 / 0.87 | 54 / 1,590 | 130 / 3,492 |
| Single vault, no recoveries | 5.26% (1.44 bp/day) | 6.2% | 37.2% | 100% | 0.24-0.37 / 0.37-0.50 | 17-27 / 671-907 | 93-103 / 2,573-2,809 |

- **Venue failure dominates the expected loss.** Of the 1.00 bp/day, venue failure takes 0.69 (2.5% a year) and
  drains take the rest.
- **The 1-in-20 sits on a cliff again.** For one vault P(loss ≥ 20%) is 4.3%, just under 5%, so the 95th percentile
  is a small loss (8.9%); bootstrapping the severities moves it between 6.3% and 36.2%. Two independent venues push
  P(≥ 20%) to 5.6% and the 1-in-20 to 47.5% (one venue lost). Read P(loss ≥ 20%) and the 1-in-100 beside it.
- **The sign is not decided.** At the upper 90% bounds of both rates, the expected loss is
  0.226 × 0.096 + 0.105 × 0.488 = 7.3% a year, or 2.0 bp/day. That is above the 1.84-1.97 excess. The severity
  bootstrap alone gives an expected loss of 2.9-4.6% a year.
- **LLP's own record** (3 drains in 1.8 pool-years, all in 2025) implies 14.4% a year in small losses. That is
  consistent only with its 2025 yield (34 bp/day excess), not with 2026's. HLP's own record (0 in 2.9 years) gives
  4.1%.

## 5. Verdict for the owner
- **Deposit size.** On central estimates the 1-in-20 of one vault is 8.9% and does not bind; the upper bootstrap and
  no-recovery values (36-37%) cap one vault at 54% of the stake. The 1-in-100 is the whole deposit, so this unit sizes
  by it: **at most 20% of the stake on one venue, or 40% split equally between HLP and LLP** (if the venues fail
  independently: 1-in-20 = 0.4 × 47.5% = 19% of the stake, 1-in-100 = 20%).
  - 2,000 €: 400 € on one venue or 800 € split, about 0-14 € a year over cash after the 12 € fixed cost; not worth
    the operational risk.
  - 50,000 €: 10,000 € or 20,000 €, about 250-590 € a year over cash (by hand from `options.csv`:
    deposit × (excess − expected loss) bp × 365 / 1e4 − fixed cost).
- **What an e-process or drawdown stop can do.** It can stop a slow decay, slowly: the kill rule (lab.anytime_v2,
  E ≥ 10) needs hundreds of calm days to decide at these sd (vaults review §6). It cannot stop a
  drain: Drift was emptied in about 12 minutes, Ostium in one batch call, GMX v1 on one day, and then contracts froze
  (Ostium at a block; GLP redemptions halted); HLP also has a 4-day lockup. A drawdown stop on LLP would have sold
  after the −5% to −9% crash days that earnings repaid within 82-118 days. The vaults review found the kill never
  fires before a jump (§6). Only the deposit size limits the loss.
- **Against the R510 carry.** R510 (Kraken + HL design-gap carry) netted 3.97 bp/day in its first 30-day look, but
  its expected decayed level is about 1.8 bp/day at 1x: 0.67 over cash, 1.62 with collateral yield
  (`docs/reviews/eea_yield_20261222.md`). A vault after the hazard (0.7-0.9 over cash) is comparable, with a fatter
  tail. Day to day they are uncorrelated; the one shared crash day was 2025-10-11 (LLP −535 bp, A4 −23 bp; vaults
  review §5). R510 keeps margin on Hyperliquid, so HLP shares its venue line. **Next to R510, put the vault slice in
  LLP (Lighter)**, at most 20% of the stake, the rest in the carry book (once `lab.gate.go_real` allows it) and
  T-bills. LLP needs 1 LIT staked per 10 USDC (vaults review §4); R447 measured that unit hedged.
- **Proposal, not registered:** a monthly monitor (`v_drainwatch`) that appends new hack-list events and pool-years
  for the 44 pools and refits `hazard.csv`; not a test, since about 25 pool-years a year narrow the interval slowly.

## 6. What was not checked
- LLP's TVL before 2026-10-21 (§1). The 125 excluded protocols (27 had 16.4 pool-years at ≥ $10M; designs not read).
- Gains, Ostium and Synthetix TVL includes traders' collateral or the debt pool: pool-years overstated, hazard
  understated. The hack list is the only numerator for pools without a share price; GLP-style trading losses are not
  in it. MLP has no hedged book here.
- gDAI's −35% and −18% DefiLlama price drops (not counted): Gains' TVL did not move (26.4 → 27.2M, 2025-01-23/24;
  23.3 → 23.7M, 2026-02-09/10), which points to a price artifact; unresolved.
- GMX, Mango and AFX outcomes come from search snippets (The Block returned 403); KiloEx's last 10% and Levana's
  outcome are not known. CEX failures have no denominator. HLP inside its 14-day steps; anything after 2026-11-10.
