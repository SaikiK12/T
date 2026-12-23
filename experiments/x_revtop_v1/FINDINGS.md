# FINDINGS: x_revtop_v1 (R930), GMX v2 top traders: do they keep winning, what do they do, can a retail trader copy it?

- **Registry id:** R930 (DONE / NULL, 1,285 trials)
- **PREREG:** `experiments/x_revtop_v1/PREREG.md`, sha256 995a314d…, frozen in commit 3cf2d4ea7 with forecasts F950-F957.
- **Read:** once, 2026-12-23T19:35:36Z (`results/.read_started`), `scripts/run_x_revtop.py read`, code committed before
  the read in bf9116861. Results are in `results/` (`t1.json`, `t2_traders.csv`, `t2_catalog.json`, `t3.json`, `t4.json`,
  `inputs.json`, `summary.json`). The post hoc label is in `results/posthoc_mirror_by_type.json`
  (`scripts/x_revtop_posthoc.py`, written after the read).

## Résumé pour le propriétaire

- **Question.** Sur GMX (une bourse de contrats perpétuels on-chain, ouverte aux résidents français), les 100 meilleurs
  traders d'une année (octobre 2024 à septembre 2025, classés sur la régularité de leurs gains semaine par semaine)
  restent-ils bons l'année suivante (octobre 2025 à septembre 2026) ? Que font-ils ? Et une personne comme vous
  peut-elle copier leur méthode ?
- **Réponse courte : non, il n'y a rien de rentable à copier.**
  - Les 100 « meilleurs » n'ont rien gagné l'année suivante. Leur ratio de Sharpe moyen vaut -0,08, soit à peu près
    zéro. Sur leur capital, ils font +10,5 %/an, mais ce chiffre ne se distingue pas du hasard (t = 0,65).
  - Des traders qui leur ressemblent (même volume, même taille, même activité) ont beaucoup perdu : -47,7 %/an sur
    leur capital. Les « meilleurs » perdent donc moins que leurs semblables. C'est un résultat réel (z = 3,75), mais
    ce n'est pas un gain.
  - Le classement visible, celui du plus gros gain en dollars (le classement de GMX), choisit des traders qui
    perdent ensuite (Sharpe -0,32, z = -3,1 ; p ajusté de Holm 0,006 unilatéral, 0,008 bilatéral).
  - 39 % des 100 meilleurs ont arrêté de trader l'année suivante.
- **Ce qu'ils font.** La plupart parient dans un seul sens.
  - 59 des 71 traders qui ressemblent à une règle connue tiennent le même sens plus de 80 % du temps. 24 sont
    presque toujours vendeurs, ce que la règle « carry » décrit aussi. 23 ressemblent à la tendance (16 sur 30 jours),
    20 d'entre eux à l'achat. 12 ressemblent aux cassures de plus haut ou de plus bas sur 20 jours. Ces étiquettes
    désignent surtout des traders qui tiennent un seul sens : la méthode ne peut pas distinguer un trader qui suit une
    règle d'un trader qui garde simplement sa position.
  - 15 sont simplement acheteurs (14) ou vendeurs (1). 9 restent inexpliqués. Aucun ne fait de tenue de marché
    (achat et vente dans la même heure).
  - Leurs gains de l'année de sélection ne se répètent pas. Les règles expliquent 2 % à 29 % de leurs positions (médiane
    par type), et rien sur l'année suivante.
- **Copier ?** Aucune copie ne bat le Livret A (1,70 %/an net) de façon fiable, une fois payés 0,045 % de frais par
  ordre (le niveau de base d'Hyperliquid), le financement et la flat tax de 31,4 %.
  - Copier leurs positions avec une heure de retard : -2,4 %/an.
  - La règle « cassure » rapporte +46,8 %/an, le « carry » +24,5 %/an et la tendance +9,8 %/an. Mais ces chiffres
    sont trop instables pour être distingués du hasard (t de 0,2 à 1,2), et le « carry » tombe à -7,6 %/an avec des
    frais triplés.
  - Ces gains viennent d'une seule année, une année de baisse (le BTC est passé de 114 000 à 83 600 $), et aucune copie
    n'atteint un t de 2. La sensibilité au BTC explique la plus grande partie du gain du « carry » (environ 14,5 des
    24,5 %/an), mais pas celui des cassures ni de la tendance.
- **Partir de rien ?** Sur 126 675 comptes qui ont commencé avec 1 000 $ ou moins, 9 sont entrés dans le top 1 % un an
  plus tard, soit 0,007 % (environ 1 sur 14 000).
  - Ce test ne permet pas de savoir si les comptes qui leur ressemblaient au départ ont mieux réussi que les autres.
    Avec 9 gagnants, il n'y a que 180 « sosies » à regarder. Un seul sosie gagnant aurait déjà voulu dire des chances
    78 fois plus élevées que la moyenne. N'en trouver aucun reste compatible avec des chances jusqu'à environ 235 fois
    plus élevées.
  - Au départ, les 9 gagnants avaient plus de capital (100 $ contre 5,6 $ en médiane), plus de volume et plus de
    levier (5 contre 2) que les autres petits comptes. C'est une description de 9 comptes, pas une recette.
- **Ce que cela change pour vous :** rien à copier sur GMX. L'argent reste sur le Livret A et le carry du labo.

## Verdict
**T1 NULL.** TOP = -0.081 (week-block z -0.96) fails its part. DIFF = +0.258 (z 3.75) passes its part. The
intersection-union rule needs both parts, so the verdict is NULL, not REVERSAL. T2, T3 and T4 are labels.

The fact behind the NULL: the formation top group did not earn in the evaluation year, but it lost much less than
accounts matched to it on activity and size. Its persistence is "not losing" rather than skill that pays.

## Data and read-time bounds
- **Account records.** GMX v2 Arbitrum `periodAccountStats`, `data/rev_gmx_20261223` (REV-DATA).
  - The evaluation frame was read with pyarrow filters `from >= 1759276800` and `to <= 1790812800`. It holds 53
    windows (asserted), and weeks 0..51 are scored.
  - The top 100's fills and position changes were read with `ts < 1790812800`.
  - Pool klines: `t < 1790812800000`. Binance funding: `hour` and `settle_ms` both below 1790812800000. Macro
    releases: `scripts/run_x_revtop.py` loads `data/macro_calendar/releases.csv` whole and drops the rows at or after
    2026-10-01 in memory (16 of its 232 rows, up to 2027-11-17). This is load-then-drop, against the PREREG's wording.
    The file holds only scheduled release times and source URLs, no venue rows or values, so nothing leaks (REV-REVIEW
    finding 8a).
- **Price data.** `data/rev_px_20261223` (new; `docs/provenance/rev_px_20261223.json`, combined sha256 2afcd2df…, 44 MB,
  1,282 files) holds Binance USD-M 1h monthly zips for 2024-08..2026-09 for 49 symbols.
  - Only month files up to 2026-09 were requested, so every row is before the cut.
  - There are 1,280 requests, all HTTP 200, at no more than 2 per second, each logged in `manifest.jsonl` with URL,
    UTC time, bytes and sha256.
  - BTC and ETH come from the pool (`klines_1h`, `klines_1m`, `binance_1m`), and SOL 1m comes from `klines_1m`.
- **GMX market config.** `markets.ts` and `tokens.ts` from the gmx-interface release branch were fetched live on
  2026-12-23T19:10Z (sha256 0e3585de…, 8268e708…; recorded in `results/inputs.json` and the manifest:
  `config_markets` at 19:10:00Z, `config_tokens` at 19:10:01Z). The code that made these two requests is not in the
  repo. `scripts/run_x_revtop.py fetch` only reads the saved `config/*.ts` files (REV-REVIEW finding 8b).
  - Of the 53 index symbols in the top 100's T2 markets, 51 map to Binance. CRO and SPX6900 do not.
  - The unmapped share of T2-market volume is 7.5% on average over the top 100. 4 traders have no mapped market and
    are reported as `NO_MAPPED_MARKET`.
- **Input check at the read.** The PREREG sha256 table matched on 15 of 15 rows. The read also checked 15
  `rev_gmx_20261223` files and 1,282 `rev_px_20261223` files against their provenance.

## T1: skill persistence against a matched control (decisive)
Each number is a mean annualized Sharpe ratio of weekly pnl (USD, net of the fees, impact, borrowing and funding each
account actually paid) over the 52 evaluation weeks. Standard errors come from a moving-block bootstrap of weeks
(block 4, 2,000 draws, seed 20261223). There are 100 top accounts and 5 controls each, drawn from a pool of 4,685.

| Group | TOP | CTRL | DIFF | z TOP | z DIFF |
|---|---|---|---|---|---|
| **Primary, top 100** | **-0.081** | **-0.339** | **+0.258** | **-0.96** | **+3.75** |
| L1 top 50 | -0.040 | -0.277 | +0.237 | -0.48 | +2.95 |
| L1 top 250 | -0.163 | -0.308 | +0.144 | -1.60 | +1.90 |
| L3 costs x2 | -0.204 | -0.439 | +0.235 | -2.41 | +3.66 |
| L3 costs x3 | -0.329 | -0.517 | +0.188 | -3.76 | +3.08 |
| L4 without the 2 plain contracts (98) | -0.055 | -0.349 | +0.294 | -0.69 | +3.84 |
| L4 without the 27 EIP-7702 accounts (73) | -0.077 | -0.343 | +0.266 | -0.79 | +4.12 |
| L9 leaderboard view, top 100 by formation USD pnl (13 overlap) | -0.324 | -0.127 | -0.196 | -3.11 | -1.50 |
| L10 without the 5 best evaluation t (95) | -0.184 | -0.335 | +0.151 | -2.05 | +2.33 |

- **L2, money view.** The equal-weight calendar-week return on capital at work, clipped at ±100% a week, simple x52:
  - top: +10.5%/yr (0.20%/week, NW t 0.65);
  - controls: -47.7%/yr (t -2.37);
  - difference: +58.2%/yr (t 3.49).

  At 2x costs the top makes -12.4%/yr and the difference +63.6% (t 3.85). At 3x costs the top makes -33.8% and the
  difference +63.3% (t 3.96).
- **L5, USD totals.** The top 100 made +100,281 USD in total over the evaluation. Their controls made -579,435 USD (the
  mean of 5 per top account, summed). The median top account made 0, and 28 of the 100 made a profit.
- **L6, individual skill.** BH at q = 0.10 finds 0 of 100 (the smallest one-sided p is 0.005). Barras-Scaillet-Wermers
  over the 4,935 eligible accounts: pi0 1.00, skilled 0.0%, unskilled 6.4%.
- **L7, attrition.** 39% of the top 100 and 44% of the controls had no evaluation activity. 9% and 14% had a record in
  week 51.
- **L8, BTC beta.** L2's difference has a beta of -0.12 to BTC's weekly return (NW t -2.74), and its alpha is
  1.07%/week (NW t 3.83).
- **L4 flags are post-cut chain state.** The contract and EIP-7702 flags behind both L4 rows were read with
  `eth_getCode` at the latest block on 2026-12-23 (`scripts/rev_gmx_fetch.py`). The free RPC keeps no historical
  state. An EIP-7702 delegation can postdate 2026-10-01, and it also signals a wallet still in use after the cut. L4 is
  a label that T1 does not use. Dropping the 27 EIP-7702 accounts moves TOP from -0.081 to -0.077 and DIFF from 0.258
  to 0.266 (REV-REVIEW finding 2).
- **Multiple testing.** Holm was run over the 10 label tests of the difference: L1 top 50 and top 250, L2's
  difference, L3 2x and 3x, both L4 variants, L8's alpha, L9 and L10. Against the one-sided bar of 0.0228 (t 2.0),
  Holm keeps L1 top 50 (adjusted p 0.006), L2 (0.002), L3 2x (0.001), L3 3x (0.005), both L4 variants (0.0006,
  0.0002) and L8 (0.0006). It drops L1 top 250 (0.057), L10 (0.030) and L9 (0.93). These adjusted p values come
  from no committed script. The formula: one-sided normal p from each z in `results/t1.json`, then Holm's step-down
  over the 10 tests. REV-REVIEW reproduced all 10 exactly. Adding L9's TOP z (-3.11) to the family gives an adjusted
  p of 0.0057 one-sided and 0.008 two-sided, so the claim that the USD-pnl leaderboard picks later losers survives
  (finding 4). The program has 9,788,811 trials
  after this row (`registry.program_trials`). No result here is a money signal.
- **Reading.** The formation ranking separates traders who lose a lot from traders who lose little or nothing. It
  does not pick traders who earn.
  - The DIFF holds after costs and without contract accounts, but shrinks to 0.15 without the 5 best.
  - Ranking by USD pnl, which is what the GMX leaderboard shows, picks the worst group of all (TOP -0.32). Large
    USD winners are often large risk takers, which matches R450 and M164/M166.

## T2: what the top traders do (catalog)
Typing uses formation hours only, in the frozen order TWO_SIDED, HEDGED, RULE (A >= 0.30 at C >= 0.30), BETA,
UNKNOWN. The catalog's columns are:
- **Eval t:** the type's mean and median T1 evaluation t.
- **R2:** the median R2 of y on the 10 signals, in formation and out of sample in evaluation.
- **Markouts:** 1 h and 7 d after their fills, in bp. Each is the volume-weighted mean per trader, then the mean over
  the type's traders.
- **Clone verdict:** T3's verdict for the type's clone family. MIRROR is the post hoc label: the same delayed copy
  restricted to the type.

| Type | Share of top 100 | Eval t mean / median | R2 in / out | Markout 1 h form / eval | Markout 7 d form / eval | Clone verdict (T3) | MIRROR by type, 1x %/yr (post hoc) |
|---|---|---|---|---|---|---|---|
| CARRY (short holders while funding > 0) | 24% | +0.40 / +0.20 | 0.04 / -0.42 | -2.4 / -52.2 | +88 / +91 | BELOW_HURDLE | -0.1 |
| TSMOM (16 of them on 30 d, 6 on 7 d, 1 on 1 d) | 23% | -0.27 / 0.00 | 0.07 / -0.23 | -16.7 / -35.3 | +104 / -181 | BELOW_HURDLE | -1.4 |
| BETA_LONG | 14% | -0.44 / 0.00 | 0.07 / -0.05 | -12.8 / +3.7 | +179 / -190 | LOSS (BETA family) | -6.7 |
| BREAKOUT_20d | 12% | -0.25 / 0.00 | 0.06 / -15.6 | +4.4 / -39.7 | +84 / -65 | BELOW_HURDLE | -1.1 |
| UNKNOWN | 9% | -0.67 / -1.02 | 0.04 / -0.17 | +0.6 / +9.3 | +56 / +12 | no clone (MIRROR only) | -8.5 |
| MR (all on MR_1d) | 5% | -0.14 / 0.00 | 0.04 / -0.31 | -15.2 / -54.0 | +40 / -69 | LOSS | -0.2 |
| NO_MAPPED_MARKET | 4% | +0.40 / +0.28 | n/a | n/a | n/a | not cloned | n/a |
| BASIS | 3% | -1.09 / -0.93 | 0.29 / -0.55 | -7.9 / +4.8 | +119 / -51 | LOSS | -9.1 |
| CASCADE_FADE | 2% | -0.67 / -0.67 | 0.08 / -0.13 | +1.9 / -16.9 | +46 / -14 | not cloned (< 3 traders) | -0.5 |
| LISTING (short new markets) | 2% | +1.95 / +1.95 | 0.19 / -0.13 | +3.6 / +12.3 | +5 / +144 | not cloned (< 3 traders) | -6.1 |
| BETA_SHORT | 1% | +1.24 | 0.02 / -1.57 | -1.9 / -89.7 | +45 / -280 | LOSS (BETA family) | +4.4 |
| HEDGED | 1% | +2.50 | 0.08 / -0.07 | -14.9 / +1.5 | 0 / -208 | not cloned | +6.9 |
| TWO_SIDED (market making) | 0% | n/a | n/a | n/a | n/a | n/a | n/a |

**Remarks on the catalog** (descriptive; the T2 measures are labels):
- **One direction dominates.**
  - 59 of the 71 rule-typed traders hold one side in at least 80% of their exposure hours. With the 15 BETA traders,
    74 of the 96 typed accounts are directional one-side holders.
  - The CARRY signal was short in 94% of formation hours on BTC and 92% on ETH. So the 24 CARRY traders are the short
    holders of a year in which BTC rose from 63,309 to 113,989 USD (Binance close).
  - 20 of the 23 TSMOM traders are long. The rule library cannot tell a rule follower from a one-side holder when the
    rule's signal is this persistent.
- **No market making.** The pooled AR(1) of hourly exposure is 0.80-1.00 for every trader (median 0.99). GMX has no
  order book, so no account can earn a maker rebate there.
- **Low and unstable fit.** The median in-sample R2 is 0.02-0.29 by type, and every type's median out-of-sample R2 is
  negative. The rules describe the direction a trader held in formation, not a rule it kept using.
- **Markouts, BTC/ETH/SOL fills on 1-minute bars.**
  - Formation: 1 m -0.3 bp (t -0.6), 5 m -1.4 (t -1.8), 1 h +1.9 (t 0.9), 1 d +37.3 (t 3.6), 7 d +77.0 (t 2.8). There
    is no short-horizon information. The formation gains come from holding over days, in sample, in a bull year.
  - Evaluation: 1 m -0.5, 5 m -0.5, 1 h -17.8 (t -3.7), 1 d +5.4 (t 0.4), 7 d -47.8 (t -1.1).
  - All mapped markets, evaluation, on 1h bars: 1 h -22.5 (t -3.3), 1 d -27.9 (t -2.0), 7 d -57.8 (t -1.2). The
    multi-day edge did not persist.
- **Oracle edge.**
  - With GMX's own execution price (post hoc variant, `oracle_exec`), BTC/ETH/SOL fills execute within 0.1-0.2 bp of
    the Binance 1-minute close in both windows (t 0.15 and -0.08). GMX's oracle execution gives no trader a price
    advantage.
  - The frozen formula P_exec = size_delta_usd / tokens returns the position's average entry price for decreases, not
    the execution price. It reads -288 bp in formation and -128 bp in evaluation, which is an artefact.
  - Restricted to increases, the frozen formula gives +10.3 bp (formation) and +48.4 bp (evaluation). This is on 1h
    bars for most markets, so it mixes up to an hour of price drift.
- **Timing.**
  - 70% of the top 100 trade with a non-uniform UTC hour profile (chi-square p < 0.01).
  - The median lift of fills within ±2 h of a US macro release is 0.36-2.06 by type. UNKNOWN is at 0.93 and CARRY at
    0.83, so no type concentrates on releases.
- **UNKNOWN (9 traders).**
  - They have the lowest directional consistency (median |mean y| 0.30) and trade the most: 6,656 formation fills for
    9 traders, against 3,726 for the 24 CARRY traders and 29-1,668 for each other type.
  - Their formation markouts are +25 bp at 1 d (t 2.2) and +56 bp at 7 d (t 2.1). In evaluation they are -54 bp at
    1 d (t -4.4) and +12 bp at 7 d.
  - Their evaluation t is the worst of the large types (median -1.02). Whatever they predicted in formation, they did
    not predict it again.

## T3: can a retail trader reproduce each clone?
Each clone holds equal capital per (trader, market) leg at 1x notional. The signal at the close of hour h is filled at
the close of hour h + 1. Costs are 4.5 bp per side (Hyperliquid tier-0 taker, no rebate), 9 bp at 2x and 13.5 bp at 3x,
plus Binance funding. The window is evaluation 2025-10-01..2026-09-30 (52 weeks). After-tax means x(1 - 0.314) when
positive. The hurdles are Livret A 1.70%/yr, cash 1.13 bp/day and the stake bar 1.52 bp/day. The Holm-adjusted p is
taken across the 7 families run, and the pass bar is one-sided 0.0228 (t 2.0).

| Clone family | Traders / legs | 1x %/yr | 2x %/yr | 3x %/yr | Gross %/yr | Funding %/yr | After tax %/yr | bp/day 1x | NW t 1x | Holm p | Formation (in sample) 1x %/yr, t | Traders' own net, mean %/yr | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BREAKOUT | 12 / 44 | +46.8 | +46.0 | +45.2 | +49.2 | -1.7 | +32.1 | +12.85 | 1.18 | 0.83 | +54.5, 1.29 | -14.7 | BELOW_HURDLE |
| CARRY | 24 / 76 | +24.5 | +8.4 | -7.6 | +33.8 | +6.7 | +16.8 | +6.72 | 0.50 | 1.00 | -6.1, -0.10 | +43.0 | BELOW_HURDLE |
| TSMOM | 23 / 74 | +9.8 | -10.5 | -30.8 | +32.0 | -1.9 | +6.7 | +2.70 | 0.23 | 1.00 | +10.1, 0.24 | -26.9 | BELOW_HURDLE |
| MR | 5 / 11 | -64.0 | -98.5 | -133.0 | -29.7 | +0.3 | -64.0 | -17.58 | -2.61 | 1.00 | -17.4, -0.52 | -12.3 | LOSS |
| BASIS | 3 / 11 | -197.1 | -358.7 | -520.3 | -36.3 | +0.8 | -197.1 | -54.15 | -10.89 | 1.00 | -123.5, -4.32 | -185.0 | LOSS |
| BETA (14 long, 1 short) | 15 / 41 | -23.5 | -23.6 | -23.6 | -21.9 | -1.6 | -23.5 | -6.46 | -0.47 | 1.00 | +57.3, 1.06 | +34.9 | LOSS |
| MIRROR (all 100, own exposure, 1 h late) | 100 / 297 | -2.4 | -2.7 | -3.0 | -1.9 | -0.2 | -2.4 | -0.66 | -1.79 | 1.00 | +19.2, 6.54 | +10.5 | LOSS |

- **No family is REPRODUCIBLE**, so F954 resolves 0. BREAKOUT, CARRY and TSMOM are positive at 1x, and their after-tax
  1x exceeds the Livret A. But their t (0.2-1.2) is far from 2. CARRY turns negative at 3x costs and TSMOM at 2x. Their
  1x gains are short or trend positions in a falling year: BTC went from 113,989 to 83,577 USD over the evaluation.
- **MR and BASIS** lose mostly to costs: hourly flips at 4.5 bp a side. Gross they lose too.
- **MIRROR.** The copy-trading view of M065 is a loss of -2.4%/yr (t -1.79) on the capital set aside. Two causes:
  - 39% of the top accounts quit, so much of the copied capital sits idle;
  - the copied exposure loses on its active hours.

  In formation, in sample (copying traders chosen on that very year), the same mirror earns +19.2%/yr (t 6.54). This
  is the survivorship trap that copy-trading pages show.
- **Latency label (BTC/ETH/SOL legs, filled 1 minute after the signal instead of 1 hour).** The results barely move:
  - BREAKOUT +45.9 -> +47.4%/yr;
  - CARRY +28.2 -> +29.9;
  - TSMOM +26.6 -> +28.6;
  - MR -68.6 -> -48.9;
  - BASIS -271 -> -194;
  - BETA -21.3 -> -21.0;
  - MIRROR -3.1 -> -2.9.

  Latency is not what separates the owner from these traders.
- **Against the traders' own net.** The traders' own evaluation return on capital, at the costs they paid on GMX, is
  +10.5%/yr on average across the top 100 (L2), with a median trader at 0.

## T4: from the bottom to the top (survivorship control)
| Cohort | Small-start accounts | Reach TOP 1% | P(TOP given small), Wilson 95% | Survivor-only rate | P(small given TOP) | Reach 100k USD capital | Lookalike lift |
|---|---|---|---|---|---|---|---|
| Primary: pre (first month 2023-07..2024-07) -> formation | 126,675 | 9 of 350 slots | 0.0071% (0.0037-0.0135%) | 9 / 7,668 = 0.117% | 9 / 350 = 2.6% | 13 (0.010%) | 0.0 (0 of 20 neighbours, for each of the 9; uninformative, see below) |
| Replication: new in formation (first record 2024-10..2025-06) -> evaluation | 11,130 | 0 of 186 slots | 0% (0-0.035%) | 0 / 1,094 | 0 / 186 | 3 (0.027%) | n/a |

- **In-sample label.** The primary T4 cohort is scored on the formation window, which REV-DATA ranked by pnl to draw
  its sample and REV-PREREG summarised before the T4 definitions and F955/F956 were written. It is an in-sample label
  on an explored window. The replication cohort (0 of 11,130 on the evaluation window) is the out-of-sample check.
  REV-REVIEW found no sign that the small-start x TOP link was computed before the freeze (finding 3).
- **Survivorship.** A view of accounts still visible a year later gives a rate 16.5 times the honest base rate (0.117%
  against 0.0071%). 94% of small starters had no formation record at all (119,007 of 126,675).
- **Lookalikes: uninformative at this base rate.** None of the 20 nearest small-start accounts of any of the 9
  small-start winners became a winner (0 of 180 neighbour slots), so the frozen lift is 0. This does not show that
  early behaviour fails to mark the future winners. With the base rate p0 = 9/126,675 = 7.1e-5:
  - the lift can only be 0 or at least (1/180)/p0 = 78, so a single winning neighbour would already have read as a
    78-fold lift;
  - the chance of no winning neighbour in 180 slots at a true lift L, (1 - L * p0)^180, is 0.97 at L = 2, 0.88 at
    L = 10 and 0.53 at L = 50;
  - 0 of 180 is consistent with a lift up to about 235 (rule of three, 3/180 over p0; the exact one-sided 95% binomial
    bound gives 232). The slots can repeat accounts, so the bound is if anything wider.

  The PREREG gave no power for this statistic. The early medians below suggest that the winners did start
  differently, but they describe 9 accounts.
- **Early medians (primary; descriptive, 9 winners).** Winners against all small starters:
  - first capital: 100 against 5.6 USD;
  - first volume: 997 against 28 USD;
  - leverage: 5.0 against 2.0;
  - win share: 0.60 against 0.00.

  The winners started larger and more levered within the "small" band. These are medians of 9 accounts, not a
  tested marker and not a recipe.

## Forecasts (written at the freeze) and outcomes
| Id | Event | p | Outcome | Resolve row |
|---|---|---|---|---|
| F950 | T1 PASS | 0.20 | 0 | F958 |
| F951 | TOP > 0 | 0.50 | 0 | F959 |
| F952 | DIFF > 0 | 0.62 | 1 | F960 |
| F953 | At least 50 UNKNOWN | 0.40 | 0 (9) | F961 |
| F954 | At least one clone REPRODUCIBLE | 0.08 | 0 | F962 |
| F955 | T4 base rate < 0.05% | 0.70 | 1 (0.0071%) | F963 |
| F956 | Lookalike lift >= 2 | 0.55 | 0 (0.0; the statistic had no power: 2.5% chance of resolving 1 at a true lift of 2) | F964 |
| F957 | At least 5 BH discoveries | 0.30 | 0 (0) | F965 |

## Cost sensitivity (1x, 2x, 3x)
- **T1.** TOP -0.081 / -0.204 / -0.329 and DIFF +0.258 / +0.235 / +0.188. In the money view, the top makes +10.5 / -12.4
  / -33.8 %/yr.
- **T3.** Per family, see the table: no family passes at any cost level.
- Every T3 number is also compared with cash (1.13 bp/day) and the stake bar (1.52 bp/day). Only BREAKOUT (+12.85)
  and CARRY (+6.72) exceed them at 1x, both with t below 1.2.

## Deviations, disclosures and what was not checked
- **Dry run before the read.** `scripts/run_x_revtop.py dryrun` ran the whole pipeline on formation rows, with
  formation as a stand-in evaluation, to test the code. It printed formation in-sample values:
  - the T1 statistic on formation (TOP 1.89), which is the selection window, so it is meaningless as a test;
  - the formation T2 type counts;
  - the in-sample T3 verdicts.

  No evaluation row was opened before `.read_started`. The T2 typing is formation-only by design, so the read
  reproduced the same counts.
- **Prices fetched before the read.** The price zips (`scripts/run_x_revtop.py fetch`) and the GMX config (a request
  whose code is not in the repo, see the data section) were fetched before the read, not inside it, so that the code could be tested on formation rows. No statistic
  was computed on evaluation-window prices before the read.
- **Oracle edge formula.** The frozen formula is wrong for decreases (it gives the average entry price). FINDINGS
  quotes the post hoc `oracle_exec` variant (GMX `executionPrice`) and the frozen formula on increases only. Both are
  labelled.
- **Choices the PREREG did not fix, made before the read and kept as written in code:**
  - trailing standard deviations and means use the 720 hours before the current bar;
  - CARRY uses only settled funding rows (`settle_ms` at or before the hour end), averaged over the last 24 hourly
    rows;
  - BASIS is 0 outside BTC and ETH;
  - patterns and R2 use the trader's mapped T2 markets;
  - the T2 span runs from the trader's first to last position change in any market;
  - R2 out of sample uses the evaluation mean for SST;
  - group markouts weight traders equally, with day-clustered variance;
  - clones start flat at the window start;
  - MIRROR carries the trader's state through the whole window;
  - L9's control pool is the eligible accounts outside the top 250 by USD pnl.
- **Funding gap.** Binance funding for the last 8 hours of 2026-09-30 settles at the cut, so the filter excludes it.
  Those hours carry 0 funding.
- **Listing dates.** They come from the first trade on disk among the 960 sampled accounts, a sample-based proxy, as
  the PREREG says.
- **Trials.** 1,285 of the planned 1,352 ran:
  - T2 covered 96 typed traders, so 96 x 13 = 1,248;
  - T3 ran 7 families, so 7 x 3 cost levels = 21;
  - T1 counts 12 and T4 counts 4.
  - Not in the 1,285 (the registry row is append-only and keeps 1,285; REV-REVIEW finding 5):
    - the post hoc MIRROR by type, 13 groups x 3 cost levels = 39 cells (`results/posthoc_mirror_by_type.json`);
    - the `oracle_exec` and increases-only oracle variants;
    - the 1-minute latency label, 7 families x 2 latencies = 14 cells (`results/t3.json`);
    - the 10-test label Holm.

    Readers of `registry.program_trials` should add these 53 or more trials.
- **Not checked:**
  - a second price source for the 49 fetched symbols (BTC/ETH come from the pool's verified folders);
  - each GMX market's index token against on-chain market data (the config file is the source);
  - the pre-cut fee schedule (REV-DATA's fee pages are live).
- **Scope.** This covers GMX only. It has no order book, so maker strategies and fee-tier advantages are out of scope
  by construction. The Hyperliquid Wayback leaderboard captures (REV-MAP's secondary source) were not used.
- **Post-read correction (REV-REVIEW finding 1, 2026-12-23).** The T4 lookalike sentences in the French summary and
  the T4 section were rewritten after the independent review. The first text read the lift of 0 as showing that
  early behaviour does not mark the winners, which this statistic cannot show. No number, verdict or forecast
  resolution changed, and nothing was rerun. The power figures in the T4 section are arithmetic on
  `results/t4.json` (k = 9, n = 126,675, 20 neighbours each).

- **Post-read corrections (REV-REVIEW findings 2-8, orchestrator, 2026-12-23).** The L4 post-cut flags, the T4 in-sample
  label, the Holm formula and L9's adjusted p, the trials left out of the count, the French wording on rule-following
  and on the falling market, the macro calendar's load-then-drop, and the GMX config fetch are now stated above. No
  number, verdict or forecast resolution changed, and nothing was rerun.

## Next step
REV-REVIEW: an independent review of look-ahead, survivorship, multiple testing and the data cut. Focus on:
- the dry run's formation printouts;
- the oracle formula deviation;
- the T2 typing order, where RULE ranks before BETA, so persistent rules absorb one-side holders.
