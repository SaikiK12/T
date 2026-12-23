# Do stakers' hedges pay the Kraken-HL carry? H-STAKE, R893 (2026-12-23)

Unit STAKEHEDGE of Kiro's wave 8. Lane `experiments/x_stakehedge_v1` (PREREG frozen in 01238f80b before any statistic
relating gaps to staking; FINDINGS there). Code: `scripts/stake_hedge_fetch.py` (Wayback and DefiLlama fetch and
parse), `scripts/run_x_stakehedge.py` (power, run), `scripts/x_stakehedge_posthoc.py`. Data:
`data/stake_hedge_20261223` (provenance `docs/provenance/stake_hedge_20261223.json`). Seen rows only (before
2026-10-01, filtered at read time).

## Résumé pour le propriétaire

- **L'idée testée.** Des gens qui « stakent » une pièce (ils la bloquent pour toucher un rendement, par exemple 5 %
  par an) et qui veulent éviter le risque de prix vendent en face un contrat perpétuel. Ils acceptent de payer le
  funding tant qu'il coûte moins que leur rendement. S'ils le font chez Kraken (qui garde leurs pièces stakées) et pas
  chez Hyperliquid (qui n'a pas de staking), le funding de Kraken devrait être plus bas sur les pièces stakables. Ce
  serait la raison durable pour laquelle Kraken paie notre carry.
- **Le résultat : non.** Sur 107 pièces et 9 mois (janvier à septembre 2026), dont 18 stakables chez Kraken, le
  funding de Kraken n'est pas plus bas là où Kraken paie du staking. La pente mesurée a même le mauvais signe
  (+0,59 au lieu de -1 attendu au maximum). Quand Kraken a coupé le staking du DOT de 11,4 % à 5,4 % par an, l'écart
  du DOT n'a pas bougé.
- **Même vrai, l'effet serait minuscule.** Le staking rapporte en moyenne 1,2 point de base par jour sur les pièces
  stakables. Les mois où Kraken paie la décote, celle-ci vaut 7,5 points par jour en moyenne, et 90 % de ces mois
  tombent sur des pièces que Kraken ne stake pas. Le staking pourrait expliquer au plus 2 % de ce que le carry gagne.
- **Ce que ça change pour vous :** rien à acheter, rien à changer. Le taux de staking de Kraken ne sert pas à
  choisir les pièces du carry. La baisse du carry (il perd la moitié de son gain en environ 6 mois) ne vient pas de
  stakers qui partent : elle ressemble à une concurrence qui rattrape l'écart. Il n'y a pas de foule de « couvreurs »
  à éviter chez Kraken.
- **Petite trouvaille secondaire :** c'est Hyperliquid qui est un peu plus bas sur les pièces stakées (-0,59 point
  par jour par point de staking), surtout à cause de l'ATOM. Pour quelqu'un qui stake et se couvre chez Hyperliquid,
  le short rapporte donc un peu moins. C'est le sujet de l'unité YIELDTRI.

## Power first
- 107 coins on Kraken PF_ and Hyperliquid's main dex with R862 controls, 961 coin-months; 18 staked by Kraken in at
  least one month. The cross-coin SD of the coin-mean gap is 9.85 bp/day (9.77 after controls); by month 29.8 (Jan)
  to 8.4 (Sep), as KRAKENWHY's 29.6 to 9.0. The staking regressor's coin-level SD after controls is 0.63 bp/day.
- MDE80 (one-sided 5%) of the P1 slope: **3.73** at the coin level, 2.23 if coin-months were independent. Both exceed
  full pass-through (1): power at -1 is 0.16. **The lane was frozen as descriptive** (`power.json`, PREREG "Power").

## Staking data
- Kraken's staking page `kraken.com/features/staking` (target of the 308 from `/features/staking-coins` since April
  2025; `/pro/staking` has no Wayback capture) embeds the Earn strategies as dehydrated react-query state:
  `EARN_STRATEGIES_SUBSCRIBER` to March 2026, `EARN_STRATEGIES_V2_SUBSCRIBER` from April. 13 monthly snapshots
  2025-09..2026-09 give flexible and bonded rates per asset (26 assets; flexible is about half of bonded, e.g. ATOM
  9.73% / 20.38% in May 2026). Crawler countries vary (US, CA, IN, LT); one-month gaps between two listings are
  filled (BTC and GRT in CA snapshots).
- In the panel window: DOT 11.4% -> 5.4% (April) -> 2.9% (August), INJ 11.9% -> 6.2% (Feb-Mar), TAO 3.5% -> 6.2%
  (March), launches NEAR (May), AVAX and HYPE (June), MON (August). ETH and SUI lost their flexible option in April
  (bonded kept). Exact announcement dates were not fetched; event days are bracketed by snapshots.
- Native yields (P2): DefiLlama charts for benqi sAVAX, kinetiq kHYPE, stake.link stLINK, rhea rNEAR (rNEAR starts
  2026-09-18, so unused); 84 points at or after 2026-10-01 dropped per chart before saving. Other unstaked chains have
  no dated public source on this host.

## Results (frozen read; details and every number in FINDINGS)
| Prediction | Result | Reading |
|---|---|---|
| P1 dose-response | b +0.59 (t +0.97), CI95 -0.60..+1.78; permutation p 0.78 | NULL, wrong sign; -1 rejected (t 2.62) |
| P1 levels | Kraken -0.004 (t -0.01); HL -0.59 (t -3.36; without ATOM t -1.10) | the gap's small move is HL's, not Kraken's |
| P0 magnitude | full pass-through explains 2.2% of the mean 7.53 bp/day discount | no material role possible |
| P2 channel | AVAX -3.38 excess at 1.32 native; HYPE +0.07; LINK -2.37 | 3 coins; frozen map: neither |
| P3 within-coin | FE +2.52 (t 1.48); events 4/13 right sign (p 0.95) | no support |
| P4 large shorts | staked -0.068 (t -0.68) on log(long/short accounts) | stakers are not KRAKENWHY's large shorts |
| P5 other venues | Earn venues +0.17..+0.30, dYdX +0.03, Lighter +0.20 | same sign everywhere: HL's effect |

A frozen-spec bug: P5's guard filter `pass` drops Binance, whose rows are the identity guard's reference (`ref`). A
post hoc rerun gives +0.17 (t 1.61). No verdict depends on it.

## What it implies
- **CARRY_KHL coin choice:** Kraken's staking rate is not a structural ex ante selector (wrong sign, 2% ceiling).
  R275's trailing 14-day mean stays. No forward lane is proposed, so no reserved-read budget is used.
- **Decay:** not a structural staking flow drying up (Kraken's rates barely moved; DOT's cut did nothing). It agrees
  with KRAKENWHY H3 and SEGMENT: a broad convergence, consistent with arbitrage being competed away.
- **Owner:** nothing to avoid at Kraken on this count. A hedged staker shorting on HL earns slightly less funding on
  staked coins (weak, ATOM-driven).
- **Next for the "who pays" question:** 90% of discount months are on coins Kraken does not stake (meme and small
  coins). The payers are more likely Kraken's own flow on those coins (KRAKENWHY: takers buy relatively more on
  discount coins) than hedgers.

## Not checked
Kraken's announcement dates; a second source for Kraken's posted rates; each Earn venue's own staking list (Kraken's
rate stands in as the yield proxy); stakers outside Kraken Earn who hedge on Kraken Futures, except through the rate.
