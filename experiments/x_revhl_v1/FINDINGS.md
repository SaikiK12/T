# FINDINGS: x_revhl_v1 (R931), Hyperliquid top traders: do they keep winning, and how often does a small account reach the top?

- **Registry id:** R931 (verdict NULL; 52 of the 1,285 planned trials ran). `registry/rounds.csv` keeps its
  REGISTERED / PENDING row from the freeze: the file is append-only with one row per lane, so the verdict is recorded
  here, in the resolve rows F973-F979 and in the M1334-M1338 notes, as the PREREG says.
- **PREREG:** `experiments/x_revhl_v1/PREREG.md`, sha256 def25bad…, frozen in commit 0d59e99ef with forecasts
  F966-F972.
- **Read:** once, 2026-12-23T22:50:55Z (`results/.read_started`), `scripts/run_x_revhl.py read`. The read code was
  committed before the read, in 61b4e48cf. Results are in `results/`: `t1.json`, `t1_top100.csv`, `t4.json`,
  `inputs.json` and `summary.json`.

## Résumé pour le propriétaire

- **Question.** Sur Hyperliquid (la plateforme de contrats perpétuels dont le labo utilise les frais comme référence,
  ouverte aux résidents français), les 100 traders aux gains les plus réguliers de février à novembre 2025
  restent-ils bons de novembre 2025 à septembre 2026 ? Le classement public choisit-il des gagnants ? Combien de
  petits comptes arrivent en haut ? Ce test refait sur Hyperliquid celui fait sur GMX (R930), avec 26 copies
  archivées du classement public, toutes datées d'avant le 1er octobre 2026.
- **Réponse courte : pas de preuve qu'ils restent gagnants. Vos frais n'effacent l'avantage que de 10 comptes
  géants, non identifiés, qui font 99 % du volume. Pour les 90 autres, les frais réduisent le gain sans l'effacer :
  ce qui manque, c'est la preuve que leurs gains durent, et la copie n'a pas été testée.**
  - Les 100 meilleurs ont continué à gagner un peu en moyenne : leur ratio de Sharpe moyen vaut +0,71 l'année
    suivante. Mais on ne peut pas exclure le hasard (z = 1,44, il faudrait au moins 2).
  - Ce test ne pouvait voir qu'un avantage fort, un Sharpe d'environ 1,4 ou plus. Le résultat ne prouve donc ni que
    l'avantage existe, ni qu'il n'existe pas : avec 95 % de confiance, le vrai Sharpe moyen du groupe se situe entre
    -0,26 et +1,68.
  - Ils ont fait mieux que des traders qui leur ressemblaient (même volume, même taille, même activité) : +0,80 de
    Sharpe d'écart, un écart net (z = 3,18). Mais ces sosies étaient à peu près à zéro (Sharpe moyen -0,08, gain
    total +19,8 millions de dollars), alors que sur GMX ils perdaient. Le groupe bat donc des comptes à peu près
    neutres, et son propre gain ne se distingue pas de zéro.
  - Sur les 4 899 comptes classés, ceux qui étaient réguliers le sont restés plus que les autres (corrélation des
    rangs 0,29, très nette). Cela ne garantit pas un gain.
  - Aucun des 4 899 comptes n'a disparu du classement pendant l'année de test : le résultat ne vient pas d'un oubli des
    perdants.
- **Le classement visible.** Le classement par gain en dollars n'a pas choisi des perdants sur Hyperliquid (Sharpe
  moyen +0,38 l'année suivante, non significatif), contrairement à GMX (-0,32). Il n'a pas choisi de gagnants fiables
  non plus. Aucune des trois vues testées (gain sur la période de sélection, gain total affiché, gain du mois affiché)
  ne tient après la correction pour les nombreux tests.
- **Les frais.** Ils ne pèsent pas de la même façon sur tout le groupe.
  - Les 100 ont gagné 41,6 millions de dollars au total sur l'année de test, pour environ 296 milliards de dollars
    échangés, soit 1,4 centime pour 100 dollars échangés. Vous paieriez 4,5 centimes pour 100 dollars à chaque ordre
    (0,045 %, le niveau de base d'Hyperliquid, sans remise).
  - Mais 10 comptes font 99 % de ce volume (293 milliards de dollars). On ne sait pas qui ils sont. Ils ont gagné
    20,1 millions, soit environ 0,7 centime pour 100 dollars. Avec 0,045 % de frais en plus, ils perdraient environ
    112 millions. Ce découpage a été fait après la lecture : c'est une description, pas un test.
  - Les 90 autres ont gagné 21,4 millions pour 2,8 milliards échangés, soit environ 77 centimes pour 100 dollars.
    Avec 0,045 % de frais en plus, ils gardent 20,2 millions (18,9 millions avec 0,09 %), et leur Sharpe moyen passe
    de 0,63 à 0,49.
  - Pour les 100 ensemble, avec 0,045 % de frais en plus, le total passe de +41,6 à -91,6 millions de dollars et le
    Sharpe moyen de +0,71 à +0,13 (-0,12 avec 0,09 %). La baisse vient surtout des 10 comptes géants.
  - Ce calcul suppose des frais qu'on n'a pas observés. On ne connaît pas les frais que ces comptes ont payés, et
    pour un compte qui payait déjà le tarif de base, ajouter 0,045 % compte ses frais deux fois.
  - Le trader médian du groupe a peu échangé (12 millions de dollars sur l'année) et a gagné environ 27 800 $.
- **Copier ?** La copie des positions (T2/T3) n'a pas été testée dans ce volet, faute de temps, ce que le
  pré-enregistrement autorisait. Le calcul des frais ci-dessus est un indice, pas un test de copie. Sur GMX, aucune
  copie ne battait le Livret A de façon fiable.
- **Partir de petit ?**
  - Le chiffre fiable vient de la deuxième cohorte. Sur 12 445 comptes à 1 000 $ ou moins le 12 novembre 2025, 3
    (0,024 %, environ 1 sur 4 100) sont arrivés dans le top 1 % des gains en septembre 2026. Ils avaient déjà échangé
    108 millions de dollars en médiane : des traders expérimentés qui avaient peu d'argent sur ce compte ce jour-là,
    pas des débutants.
  - La première cohorte (13 335 comptes à 1 000 $ ou moins le 26 janvier 2025) donnait aussi 3 réussites, mais 2
    sont des erreurs de mesure. La copie du 26 janvier 2025 donne le gain sur les contrats perpétuels seuls, et les
    copies suivantes y ajoutent souvent le gain spot (achat et vente de jetons). Mesurés de la même façon au début
    et à la fin, l'un des deux a perdu environ 1 million de dollars sur la période, et l'autre a gagné 5,8 millions,
    sous le seuil du top 1 % (11,5 millions). Le seul vrai gagnant avait déjà 5,6 millions de dollars sur son compte
    un mois après le départ. Ce chiffre de 3 n'est donc pas fiable. On ne le compare plus non plus à GMX (1 sur
    14 000) : là-bas, la cohorte comptait des comptes petits pendant leurs premiers mois, ce qui ne mesure pas la
    même chose.
  - Sur ces 13 335 comptes, 104 (0,8 %) avaient au moins 100 000 $ à la fin. Ce chiffre-là n'est pas touché par
    l'erreur.
  - Presque toutes les places du top 1 % vont à des comptes qui avaient déjà plus d'un million de dollars au départ :
    236 des 252 dans la deuxième cohorte.
  - L'illusion du survivant : si l'on ne regarde que les comptes encore visibles à la fin, la part des petits comptes
    arrivés à 100 000 $ passe de 0,78 % à 3,15 %, 4 fois plus. Les trois quarts des petits comptes n'étaient plus
    dans le classement à la fin.
- **Limites.** Une seule année de test, pendant une baisse (le bitcoin est passé d'environ 101 500 $ à 77 600 $).
  Les gains sont ceux que le classement affiche. Pour beaucoup de comptes, ils comprennent aussi les gains sur le
  spot, pas seulement ceux sur les contrats perpétuels. On n'a pas vérifié séparément qu'ils déduisent tous les frais
  et financements.
- **Ce que cela change pour vous : rien à copier.** L'argent reste au Livret A et dans le carry du labo. Sur GMX,
  aucune copie ne battait le Livret A de façon fiable. Sur Hyperliquid, la copie n'a pas été testée. Vos frais
  n'effacent l'avantage mesuré que de 10 comptes géants ; pour les 90 autres, rien ne prouve que leurs gains durent.

## Verdict
**T1 NULL.** TOP = +0.713 (z 1.44) fails its part. DIFF = +0.796 (z 3.18) passes its part. The intersection-union
rule needs both parts, so the verdict is NULL, not REVERSAL. No address was absent from the end capture, so the
DATA_GAP rule did not apply. Every other result below is a label.

The pattern matches R930 on GMX: the formation top group beats accounts matched to it on activity and size, but its
own mean is not distinguishable from zero. Three things differ from GMX. The top group's point estimate is positive
(+0.71 against -0.08 on GMX), the matched controls are about flat (-0.083 against -0.339 on GMX), and the USD-pnl
leaderboard view does not pick later losers. The power is much lower here (see the power section), so this NULL is
weak evidence of no skill.

## Data and read-time bounds
- **Leaderboard captures.** `data/rev_hl_20261223` (REV2-DATA): 26 Wayback captures of
  `stats-data.hyperliquid.xyz/Mainnet/leaderboard`, 2025-01-26..2026-09-14, all before the cut.
  - Formation nodes were read from `panel/formation_long.parquet` with the pyarrow filter `ts in` the pre start and
    the 9 formation nodes, exactly as `scripts/x_revhl_power.py`.
  - Evaluation rows were read once from `evaluation/evaluation_long.parquet` with the filter `ts in` the 12 evaluation
    nodes. The largest ts is 20260914031920, asserted below 20261001000000.
  - The rows per node equal `captures.csv` at all 12 nodes (27,028 at the boundary to 45,028 at the end).
  - For the 4,899 eligible addresses, the boundary values in the evaluation file equal those in the formation file
    (pnl, volume and account value; asserted).
- **BTC (L8 only).** Binance BTCUSDT 1h closes from the pool (`data/klines_1h`), read with `t < 1790812800000`, at the
  last bar closed at or before each node (1.4 to 59 minutes before it).
  - At the read, the 12 node closes equalled the close of the last 1-minute bar of the same hour in `data/klines_1m`
    on 12 of 12 (max relative difference 0). That file is not an independent source (next bullet).
  - **Disclosure: both pool files fail their provenance records** (REV2-REVIEW finding 4).
    - `data/klines_1h/BTCUSDT.parquet`: sha256 106179b0… and 4,646,094 bytes on disk, against ee2577fa… and
      4,534,008 bytes in `docs/provenance/klines_1h.json` (recorded 2026-10-20).
    - `data/klines_1m/BTCUSDT.parquet`: sha256 d6c85a10… and 192,799,436 bytes on disk, against 9e2c7fd7… and
      188,363,568 bytes in `docs/provenance/klines_1m.json`.
    - Both were rewritten on 2026-12-21, the 1-minute file at 18:35:25Z and the 1h file 20 s later. So the 1-minute
      match does not check the 1h file against a verified copy. The PREREG pinned `docs/provenance/klines_1h.json`,
      which matches its pinned hash. This lane did not cause the rewrite; it is flagged to the orchestrator.
  - **Verified second source (REV2-REVIEW, after the read).** The reviewer compared the 12 node closes with the
    monthly zips in `data/binance_1m/um/BTCUSDT`, whose 8 months each carry the sha256 recorded in
    `docs/provenance/binance_1m.json`. The closes are equal on 12 of 12 (relative difference 0), and the spot zips
    differ by at most 0.065%. So L8's inputs are right. The fix step did not repeat this check.
- **Input check at the read.** The PREREG sha256 table matched on 13 of 13 rows. All 80 files of
  `data/rev_hl_20261223` matched their provenance (combined sha256 314c930d…).
- **Formation build.** It reproduced `power.json` before any evaluation row was read:
  - 10,928 addresses present at all 9 formation nodes, 4,899 eligible and a control pool of 4,649;
  - matching balance (standardized mean differences) -0.0049, -0.0143 and -0.0066;
  - L9/L9b/L9c overlaps with the top 100 of 7, 6 and 6;
  - an L4 subset of 2,760 with 27 overlapping the top 100;
  - T4 cohorts of 13,335 and 12,445.

## T1: skill persistence against a matched control (decisive)
Each number is a mean annualized Sharpe ratio of node-to-node pnl over the 11 evaluation sub-periods (2025-11-12 to
2026-09-14, 305.2 days; sub-periods of 1.9 to 84.7 days). The pnl is the change in the leaderboard's allTime pnl
(`pnl_cum`), which includes spot pnl for a large share of accounts; the code and the PREREG call it perp pnl (see
"pnl basis" in the disclosures). T1 compares the same field at every node. The standard errors come from an iid
bootstrap of the 11 sub-periods, drawn jointly for all
addresses, with each Sharpe re-estimated, 2,000 draws, seed 20261223, scaled by sqrt(11/10). There are 100 top
addresses and 5 controls each, drawn from a pool of 4,649 (453 distinct controls).

| Group | TOP | CTRL | DIFF | z TOP | z DIFF |
|---|---|---|---|---|---|
| **Primary, top 100** | **+0.713** | **-0.083** | **+0.796** | **1.44** | **3.18** |
| L1 top 50 | +0.652 | -0.075 | +0.727 | 1.38 | 1.69 |
| L1 top 250 | +0.534 | -0.050 | +0.584 | 1.09 | 3.14 |
| L3 costs 2x (+4.5 bp of volume) | +0.127 | -0.311 | +0.438 | 0.25 | 2.26 |
| L3 costs 3x (+9 bp of volume) | -0.118 | -0.504 | +0.386 | -0.24 | 1.88 |
| L4 retail size (capital scale <= 100k USD; 27 overlap) | +0.273 | -0.404 | +0.676 | 0.67 | 2.42 |
| L7 worst case (absent addresses book minus their last value) | +0.713 | -0.083 | +0.796 | 1.44 | 3.18 |
| L9 leaderboard view, top 100 by formation USD pnl (7 overlap) | +0.383 | -0.158 | +0.541 | 0.86 | 1.60 |
| L9b by the boundary capture's allTime pnl, the page's default view (6 overlap) | +0.356 | +0.043 | +0.313 | 0.73 | 0.75 |
| L9c by the boundary capture's month pnl (6 overlap) | +0.679 | -0.057 | +0.736 | 1.99 | 0.76 |
| L10 without the 5 best evaluation Sharpes (95) | +0.493 | -0.100 | +0.593 | 0.97 | 2.74 |

The standard errors of the primary row are 0.495 (TOP), 0.597 (CTRL) and 0.250 (DIFF).

- **L2, money view.** The equal-weight sub-period return on account value, clipped at ±100% per sub-period, as a
  simple annualized sum:
  - top: +61.7%/yr (drift t 1.23);
  - controls: -0.8%/yr (t -0.02);
  - difference: +62.5%/yr (t 3.44; Holm 0.079, so not significant after Holm).

  At 2x costs the top makes +19.9%/yr (t 0.42) and the difference +42.6%/yr (t 2.87). At 3x costs the top makes
  -5.7%/yr (t -0.13) and the difference +34.2%/yr (t 2.50). The PREREG's MDE80 for L2 is 118%/yr, so L2 is a label
  only. The account value includes spot, vault equity and staking, so it is an approximate capital.
- **L5, USD totals.**

  | Cost level | Top 100 total | Controls (mean of 5, summed) | Median top address | Top addresses with pnl > 0 |
  |---|---|---|---|---|
  | 1x (as reported) | +41,572,289 | +19,765,343 | +27,791 | 71 |
  | 2x (+4.5 bp of volume) | -91,561,214 | -24,306,156 | +2,178 | 61 |
  | 3x (+9 bp of volume) | -224,694,716 | -68,377,655 | +1.69 | 52 |

  By arithmetic on these rows, the top 100 traded about 295.9 billion USD over the evaluation, and their total pnl
  was 1.41 bp of that volume. **Post hoc descriptive** (from `results/t1_top100.csv`, not a test): 10 addresses did
  99.1% of that volume; the median top address traded 12.2M USD; among the 89 with volume, the median pnl was 10.4 bp
  of volume, and 55 of them earned more than 4.5 bp.
  - **Where the cost flip comes from (post hoc descriptive, REV2-REVIEW finding 1; not a test).**
    - The 10 highest-volume addresses traded 293.1B of the 295.9B USD (99.06%) and earned +20.1M, about 0.7 bp per
      USD. With 4.5 bp added they lose about 111.8M, and 243.6M with 9 bp.
    - The other 90 earned +21.4M on 2.78B USD, about 77 bp per USD. They keep +20.2M with 4.5 bp added and +18.9M
      with 9 bp. Their median pnl falls from about 9,800 to 3,600 USD at 2x.
    - So the whole flip of the USD total, from +41.6M to -91.6M, comes from the 10.
    - These USD figures are arithmetic on `results/t1_top100.csv` (`eval_pnl`, `eval_volume`), recomputed in the fix
      step.
    - In Sharpe terms (REV2-REVIEW's recomputation from the evaluation panel after the read; not repeated here), 0.46
      of the 0.59 drop of TOP from 1x to 2x comes from the 10, whose 2x Sharpes range from -8.7 to +0.2. The other
      90's mean Sharpe is 0.63, 0.49 and 0.34 at 1x, 2x and 3x.
    - The 10 were not identified (REV2-REVIEW: none has a display name). Two of them rank 1 and 3 by formation
      Sharpe.
- **L6, individual skill.** BH at q = 0.10 finds 3 of 100 (smallest one-sided p 2.1e-5, Student t with 10 df). 71 of
  the 100 have a positive evaluation drift t. Barras-Scaillet-Wermers over the 4,899 eligible addresses: pi0 0.73,
  skilled 4.8%, unskilled 16.7%. The 11 sub-periods share market moves, so these per-address tests are correlated;
  this is a label.
- **L7, attrition and gaps.** All 4,899 eligible addresses are present at all 12 evaluation nodes: none was absent
  from the end capture and none needed interpolation. The universe's volume rule (at least 10M USD at the boundary)
  kept every account on the board, as REV2-DATA expected. So the worst-case variant equals the primary. 11% of the
  top 100 and 7.9% of the distinct controls had no evaluation volume: they stopped trading but stayed on the board,
  and count as idle.
- **L8, BTC beta.** L2's difference on BTC's sub-period return, by GLS with variance proportional to length: alpha
  +58.8%/yr (t 3.36, 9 df; Holm 0.10) and beta -0.14 (t -1.41). BTC's 1h close went from 101,495 USD at the boundary to
  77,584 USD at the end, with a low of 60,522 at the 2026-06-27 node.
- **L11, rank persistence.** The Spearman correlation of the formation score with the evaluation Sharpe over all
  4,899 eligible addresses is 0.293 (se 0.044, z 6.61). This is the strongest persistence result in the lane: across
  the whole universe, accounts with steadier formation pnl had steadier evaluation pnl. It does not say that the top
  group earns.
- **Multiple testing.** Holm was run over the 29 label statistics in `results/t1.json` (`labels.holm`), as fixed in
  the runner before the read:
  - Each p is one-sided in the direction of the statistic's sign: normal for the bootstrap z values, Student t for
    the drift and GLS t values (10 df for L2 and L3's money view, 9 df for L8). Holm is also given on two-sided p.
  - Three tests stay significant at the one-sided bar of 0.02275 (z 2.0):
    - L11 (adjusted p 5.5e-10);
    - the worst-case DIFF of L7 (0.021), which here equals the primary DIFF;
    - L1 top 250's DIFF (0.0227, just under the bar; 0.045 two-sided).
  - Everything else fails after Holm, including:
    - L2's difference (0.079) and L10's DIFF (0.079);
    - L8's alpha (0.10) and L4's DIFF (0.18);
    - L9c's TOP (0.44) and L9's DIFF (0.88).
  - The program holds 9,790,378 trials (`registry.program_trials()`, with this row). Nothing here is a money signal.
- **Reading.**
  - The formation top group beat lookalikes that were about flat, and its own mean (+0.71) cannot be told apart from
    zero. The controls' CTRL is -0.083 (se 0.597, z -0.14), L2's controls make -0.8%/yr (t -0.02), and L5's control
    total is +19.8M USD at 1x. This differs from GMX, where the controls lost (R930 CTRL -0.339, L2 controls
    -47.7%/yr) (REV2-REVIEW finding 5).
  - The group's edge per unit of volume (1.41 bp) is thin because 10 accounts carry 99% of the volume. An extra 4.5 bp
    of volume takes TOP to +0.13 and the group's USD total from +41.6M to -91.6M. The USD flip comes from those 10;
    the other 90 keep +20.2M (L5).
  - The extra 4.5 bp is an assumption, not an observation. The fees these accounts paid were not observed, and for an
    account that already paid a tier-0 taker fee, the 2x level counts that fee twice. So the 2x and 3x levels are a
    stress test of the reported pnl. They do not measure the fee gap between a retail taker and these accounts.
  - The USD-pnl views (L9, L9b, L9c) are positive but not significant. The GMX result that the dollar leaderboard
    picks later losers (R930 L9, z -3.11) does not replicate on Hyperliquid.

## Power: what this NULL can and cannot say
- **At the read, the standard errors were smaller than the formation estimates.** The PREREG's figures were TOP
  0.59-1.03 and DIFF 0.25-0.88. At the read they were TOP 0.495 and DIFF 0.250.
- **MDE80 at the realized standard errors**, (2.0 + 0.84) x se:
  - TOP: 1.41;
  - DIFF: 0.71.
- **What the NULL covers.** The 95% interval of TOP is -0.26 to +1.68. A top group with a true mean Sharpe of 1
  would pass the TOP part only about half the time (P(z >= 2) = 0.51 at se 0.495). So this NULL is weak evidence of
  no skill.
  - What it does show: a mean Sharpe above about 1.7, the level of steady market making, lies outside the 95%
    interval.
  - The group's margin per unit of volume (1.41 bp) is below a retail taker fee because 10 accounts with 99% of the
    volume earned about 0.7 bp. The other 90 earned about 77 bp (L5, post hoc).

## T4: from small to top, with a survivorship control (label)
TOP is the top 1% of the frozen pnl gain between the start and the end capture, among the start addresses present at
the end, ties by address. The gain is `pnl_cum` at the end minus at the start: perpAllTime at 2025-01-26 and allTime
at the end for the primary cohort, allTime at both ends for the replication. LARGE is an account value of at least
100,000 USD at the end. Every small start is in the denominator. Wilson 95% intervals are given in %.

**Impact note (REV2-REVIEW finding 2, after the read): the primary gain mixes two pnl fields, and 2 of its 3
small-start hits are artefacts.**
- **The cause.** The frozen gain (`PREREG.md:182-183`; `lab/revhltop.t4_outcomes`, applied at
  `scripts/run_x_revhl.py:444`) subtracts the snapshot's `pnl_cum`, its perpAllTime pnl (`lab/revhl.py:55-57`), from
  the end capture's allTime pnl. Its premise, that allTime from 2025-02-27 on equals the earlier perpAllTime
  (`lab/revhl.py:12-14`), does not hold for many accounts: their later allTime carries spot pnl ("pnl basis" in the
  disclosures).
- **`0xa4f76156…` (artefact).**
  - On 2025-01-26: perpAllTime pnl 424,932 USD, allTime pnl 13,574,351 (perp plus spot).
  - On 2025-02-27: allTime 13,574,349. At the end: allTime 12,575,360, with an account value of 21 USD.
  - The frozen gain is 12,575,360 - 424,932 = +12,150,427, above the TOP threshold of 11,471,117. On the same field
    at both ends, it lost 998,991 USD.
- **`0x7e4e766d…` (artefact).**
  - On 2025-01-26: perpAllTime pnl -9,358, allTime pnl 8,191,515. At the end: allTime 14,029,139.
  - The frozen gain of +14,038,497 includes about 8.2M of spot pnl made before the start. On the same field it gained
    5,837,624, below the threshold.
- **`0xd2822324…` (genuine).** It had no perp record on 2025-01-26 (perpAllTime pnl and volume 0), an allTime pnl of 0
  on 2025-02-27, and +15,789,780 at the end. Its account value was 5,553,555 USD on 2025-02-27, so it did not grow
  from a small balance.
- **The rest of the primary TOP set is exposed in the same way.** 147 of the 149 TOP slots carry more than 1,000 USD
  of spot pnl at the start, in absolute value (131 positive, 16 negative), with a median of 8.8M USD against the
  11.5M threshold. Separately, 2,645 snapshot rows have a perpAllTime pnl of exactly 0 despite positive perp volume.
  1,707 of them are small starts, and 2 hold TOP slots.
- **Recount.** A reviewer heuristic recount on one field (REV2-REVIEW; not a result) gives 2 small-start winners
  instead of 3, and 135 TOP slots instead of 140 for starts above 1M USD.
- **Source of these values.** The fix step re-read the 2025-01-26 and 2025-02-27 rows of `panel/formation_long.parquet`
  and the end rows of `evaluation/evaluation_long.parquet` (pyarrow filter `ts in [20260914031920]`, before the cut).
  The frozen `t4_outcomes` reproduced the 149 TOP slots, the threshold and the three hits. `results/` was not
  rewritten.
- **What this changes.**
  - The primary count of 3 of 13,335 is not reliable: only 1 of the 3 is clean.
  - The base rate to quote is the replication's 3 of 12,445 (0.024%, about 1 in 4,100). It uses allTime at both ends,
    and no address on the board had a cumulative-volume decrease during evaluation (REV2-REVIEW), so it is clean. All
    3 of its hits were experienced high-volume traders.
  - Affected, in the primary cohort: TOP, P(TOP given small), the survivor-only TOP rate, P(small given TOP), the TOP
    column of the start-size bands, the strata's TOP counts and the descriptive medians. They are marked "affected"
    below.
  - Unaffected: LARGE (account value), presence at the end (3,300), the survivor ratio of 4.0 (n_small / n_present),
    and the whole replication cohort.
  - The comparison with GMX's 1 in 14,000 is withdrawn ("Against R930" below). F977's outcome stands (see the
    forecasts section).

| Cohort | Small starts (<= 1,000 USD) | Present at the end | TOP | P(TOP given small) | Survivor-only TOP rate | P(small given TOP) | LARGE |
|---|---|---|---|---|---|---|---|
| Primary: 2025-01-26 -> 2026-09-14 | 13,335 | 3,300 (24.7%) | 3 of 149 slots (affected: 1 clean) | 0.0225% (0.0077-0.0661%) (affected) | 3 / 3,300 = 0.091% (affected) | 3 / 149 = 2.0% (affected) | 104 = 0.78% (0.64-0.94%); survivor-only 3.15% |
| Replication: 2025-11-12 -> 2026-09-14 | 12,445 | 12,445 (100%) | 3 of 252 slots | **0.0241% (0.0082-0.0709%)** | same (all present) | 3 / 252 = 1.2% | 183 = 1.47% (1.27-1.70%) |

- **Survivorship.** In the primary cohort, a view of the accounts still on the board at the end gives rates 4.0 times
  the honest base rates. For LARGE that is 3.15% against 0.78%, which the field mix does not touch. The TOP rates
  (0.091% against 0.0225%) are affected, but their ratio is n_small / n_present, so it is not. Three quarters of the
  small starts were off the board at the end.
  - The board keeps only accounts with at least 100k USD of value or 10M USD of volume, so "off the board" does not
    mean the account was closed.
  - In the replication cohort, every small start had at least 10M USD of volume, so all stayed on the board.
- **Start-size bands, primary** (all 45,397 snapshot addresses):

  | Start value | Addresses | Present at the end | TOP (affected) | LARGE |
  |---|---|---|---|---|
  | <= 1k USD | 13,335 | 3,300 | 3 (0.022%) | 104 (0.78%) |
  | 1k-10k | 4,076 | 1,344 | 2 (0.049%) | 42 (1.03%) |
  | 10k-100k | 20,017 | 4,987 | 0 (< 0.019%) | 1,480 (7.4%) |
  | 100k-1M | 6,513 | 4,092 | 4 (0.061%) | 1,928 (29.6%) |
  | > 1M | 1,456 | 1,160 | 140 (9.6%) | 593 (40.7%) |

  As computed, 140 of the 149 TOP slots went to accounts that started above 1M USD. The TOP column is affected by the
  field mix (impact note), and the reviewer's one-field heuristic gives 135. So "starts above 1M USD take most TOP
  slots" holds only with that caveat. The clean evidence is the replication: 236 of 252 TOP slots went to starts
  above 1M USD (16.4% of that band). A top-1% USD gain mostly needs a large account.
- **Behaved-alike strata.** The strata split small starts by their perp volume in the 30 days before the start:

  | Cohort | No volume | At or below the median | Above the median |
  |---|---|---|---|
  | Primary (median 982,168 USD) | 8,530: TOP 3 (0.035%), LARGE 65 (0.76%) | 2,403: TOP 0 (< 0.16%), LARGE 19 (0.79%) | 2,402: TOP 0 (< 0.16%), LARGE 20 (0.83%) |
  | Replication (month volume, median 677,859 USD) | 8,427: TOP 0 (< 0.046%), LARGE 99 (1.17%) | 2,009: TOP 0 (< 0.19%), LARGE 29 (1.44%) | 2,009: TOP 3 (0.149%; 0.051-0.438%), LARGE 55 (2.74%) |

  With 3 hits per cohort, the strata can only bound the rates. The primary row's TOP counts are affected (impact
  note); its LARGE counts are not. Only 1 of the primary's 3 hits is clean, so the earlier reading that the two
  cohorts disagree on where the hits sit does not stand.
- **Descriptive medians (3 accounts per cohort; not a tested marker, not a recipe).**
  - Primary small-start TOP accounts against all small starts (affected: 2 of the 3 accounts are artefacts, so these
    medians do not describe winners):
    - start value: 6.15 against 0.34 USD;
    - cumulative volume: 10.3M against 2.5M USD;
    - 30-day volume: 0 against 0;
    - cumulative pnl: 0 against -136 USD.
  - Replication small-start TOP accounts against all small starts:
    - start value: 0.38 against 0.51 USD;
    - cumulative volume: 108M against 26M USD;
    - month volume: 17.9M against 0 USD;
    - cumulative pnl: +275,683 against -10,132 USD.
  - The replication's "small" winners were experienced high-volume traders who held little in that account on that
    date. Small means small capital on one date, not a new account (PREREG).
- **Against R930 (qualified after REV2-REVIEW finding 2).** GMX gave 9 of 126,675 small starters in the top 1%
  (0.0071%, about 1 in 14,000). Its cohort counted accounts whose largest capital in their first 3 calendar months
  was at most 1,000 USD (`experiments/x_revtop_v1/PREREG.md:207-208`). On Hyperliquid, the primary count is not
  reliable (impact note). The clean rate, the replication's 3 of 12,445 (about 1 in 4,100), counts accounts that
  were small on one date but had at least 10M USD of volume. The cohorts measure different things, so the earlier
  comparison (about 1 in 4,400 on Hyperliquid against 1 in 14,000 on GMX) is withdrawn.

## T2 and T3: not run
- **Decision.** T2 (cloning) and T3 (retail copy) are optional labels. They were not run. The decision was taken
  before the read, for the unit's 60/75-minute time limit (`campaign/UNIT_RULES.md` section 2), as the PREREG allows
  ("If T2/T3 are not run (fills or candles unavailable, or no time), FINDINGS says so, their trials are not counted").
- **What this means.**
  - No fills and no candles were fetched, and no Hyperliquid info API request was made.
  - Their trials are not counted.
  - M1337 and M1338 are marked UNTESTED.
- **What remains open.** The lane reads once, so a fill-based cloning or copy test of Hyperliquid top traders needs
  a new lane.
- **The proxy available here (not a copy test).** L3 and L5 show that the top group's edge is about 1.4 bp per unit of
  volume, because 10 accounts carry 99% of it at about 0.7 bp; the other 90 earned about 77 bp (L5, post hoc). A
  retail copier would pay 4.5 bp on every trade, on top of any delay cost. As reported, that erases the 10's margin
  but not the other 90's. Whether a delayed copy of the 90 keeps any of it was not tested.

## Forecasts (written at the freeze) and outcomes
| Id | Event | p | Outcome | Resolve row |
|---|---|---|---|---|
| F966 | T1 PASS | 0.11 | 0 (NULL) | F973 |
| F967 | TOP > 0 | 0.55 | 1 (+0.713) | F974 |
| F968 | DIFF > 0 | 0.62 | 1 (+0.796) | F975 |
| F969 | L9 TOP < 0 | 0.60 | 0 (+0.383) | F976 |
| F970 | P(TOP given small start) < 0.10% | 0.65 | 1 (0.0225%) | F977 |
| F971 | At most half of the 13,335 small starts present at the end | 0.55 | 1 (3,300, 24.7%) | F978 |
| F972 | At least 5 BH discoveries at q = 0.10 | 0.40 | 0 (3) | F979 |

The Brier score of these 7 forecasts is 0.172.

**F970/F977 after REV2-REVIEW finding 2.** F977's outcome (1) stands. P(TOP given small) < 0.10% holds for any count
up to 13 of 13,335, and the clean count is at most 3. The quoted 3/13,335 includes the two artefacts of the T4 impact
note. `registry/forecasts.csv` is append-only, so the row's note is left as written.

## Cost sensitivity (1x, 2x, 3x)
Costs add 4.5 bp of volume once (2x) and twice (3x) to the pnl the leaderboard reports. This assumes the traders paid
about nothing. The fees they paid were not observed, and for an account that already paid a tier-0 taker fee the 2x
level counts it twice (T1 Reading).

| Measure | 1x | 2x | 3x |
|---|---|---|---|
| T1 TOP | +0.713 | +0.127 | -0.118 |
| T1 DIFF | +0.796 | +0.438 | +0.386 |
| L2 top, %/yr | +61.7 | +19.9 | -5.7 |
| L2 difference, %/yr | +62.5 | +42.6 | +34.2 |
| L5 top total, USD | +41.6M | -91.6M | -224.7M |
| L5, the 10 highest-volume top addresses, USD (post hoc) | +20.1M | -111.8M | -243.6M |
| L5, the other 90 top addresses, USD (post hoc) | +21.4M | +20.2M | +18.9M |
| Mean Sharpe of the other 90 (post hoc, REV2-REVIEW) | +0.63 | +0.49 | +0.34 |

- **Hurdles.** L2's top at 1x is +16.9 bp/day, above cash (1.13 bp/day) and the stake bar (1.52 bp/day). But its t is
  1.23, and it is the traders' own return on their own account. It is not a strategy the owner could run.
- **The owner's bar.** No copy was tested (T3 not run), so nothing here is compared with the after-tax Livret A
  (1.70%/yr).

## Deviations, disclosures and what was not checked
- **Dry run before the read.** `scripts/run_x_revhl.py dryrun` ran the formation part on the real formation nodes and
  the evaluation part on a synthetic panel: random walks for the eligible addresses, with absences planted, synthetic
  BTC returns and a synthetic T4 end capture. It did not use formation as a stand-in evaluation, so no in-sample
  statistic was printed. It also read BTC 1h/1m closes at the formation nodes, as a check of the code path. With no
  planted effect it read NULL at z near 0. With the top 100 planted at a Sharpe of 3 it read PASS (z 8.4 and 7.8). No
  evaluation row was opened before `.read_started`. The synthetic outputs were written to `/tmp` and deleted.
- **Choices the PREREG did not fix, fixed in the runner's docstring before the read:**
  - the Holm family: 29 label statistics, each with a one-sided p in the direction of its sign;
  - L5 and L7 count distinct controls;
  - L7's "no evaluation volume" means a zero sum of positive volume steps;
  - L10's tie rule.
- **Holm direction.** Taking the one-sided p in the direction of the observed sign is the claim-as-quoted reading of
  the PREREG. It is twice as lenient as a fixed direction, so the two-sided Holm values are given beside it. Against
  the same 0.02275 bar, two of the three Holm-significant labels fail on two-sided p: L1 top 250's DIFF (0.045) and
  L7's worst-case DIFF (0.041). L11 holds either way.
- **pnl basis (corrected after REV2-REVIEW finding 3).**
  - The pnl is the leaderboard's allTime pnl from 2025-02-27 on (`pnl_cum`). It includes spot pnl for a large share of
    accounts. `lab/revhl.py:12-14`, the PREREG and the first version of this file call it perp pnl.
  - REV2-DATA's "from 02-27 on, allTime is perp, mostly" (306 of 388 idle accounts) rests on a selection that assumes
    the answer: accounts whose 2025-02-27 volume equals their perp-only volume.
  - The committed `formation_structure.json` (`alltime_meaning_first_pair`) does not show that split. 784 of its
    1,219 idle accounts had spot pnl on 2025-01-26. 1,050 of the 1,219 have a 2025-02-27 allTime pnl equal to the old
    perp-plus-spot value and 602 equal to the perp-only value. The counts overlap on the 435 accounts without spot
    pnl, so of the 784, about 615 kept the spot part and about 167 dropped it.
  - REV2-REVIEW's test that does not condition on volume (947 accounts idle around both captures, 683 of them with
    spot pnl on 2025-01-26) gives 450 perp-plus-spot against 231 perp-only.
  - T1 is consistent. It compares the same field at every node, and no top-100 or evaluation address had a
    cumulative-volume decrease, the sign of a field switch; 4 of the 453 controls had one, in formation only
    (REV2-REVIEW). L3's extra 4.5 bp then also applies to any spot volume in the field.
  - T4's primary cohort is not consistent: see the next bullet.
  - REV2-DATA showed that the pnl excludes deposits, withdrawals and transfers. Whether it nets every fee, rebate and
    funding payment was not checked separately.
- **T4 primary gain (REV2-REVIEW finding 2).** The frozen primary gain subtracts the snapshot's perpAllTime pnl from
  the end capture's allTime pnl. 2 of the 3 small-start hits, `0xa4f76156…` and `0x7e4e766d…`, are artefacts of that
  mix. The primary TOP-based results are not reliable, and the replication's 3 of 12,445 is the base rate. The frozen
  rule is unchanged and T4 is a label, so no new lane is opened. See the impact note in the T4 section.
- **Account value is approximate capital.** It counts spot tokens, vault equity and staking. This affects L2, L4's
  capital scale and T4's LARGE.
- **Who the accounts are.** Vaults, sub-accounts and system accounts stay in the universe; no point-in-time flag exists.
  No address was labelled, and the 10 high-volume accounts were not identified.
- **BTC provenance mismatch (corrected after REV2-REVIEW finding 4).** Both pool files, `data/klines_1h` and
  `data/klines_1m` BTCUSDT, fail their provenance records; both were rewritten on 2026-12-21. The 1-minute match is
  therefore not a second source. REV2-REVIEW confirmed all 12 node closes against provenance-matched
  `data/binance_1m` monthly zips (data section).
- **Overlap with GMX.** The HL formation window shares 2025-10-01..11-12 with R930's evaluation window, including the
  2025-10-10 crash. The HL evaluation window lies inside R930's. The windows were fixed by calendar rules (REV2-DATA).
- **Trials.**
  - 52 of the planned 1,285 ran: T1 16 (the primary and L1-L11 as counted in the PREREG) and T4 36.
  - T2 and T3 (up to 1,233) did not run.
  - Not in the count: the 29-test label Holm, the post hoc volume descriptives in L5, and the post hoc split of the
    top 100 by volume added after REV2-REVIEW (descriptive).
  - The R931 row keeps its planned 1,285 (append-only), so `registry.program_trials()` (9,790,378 with this row)
    overstates this lane by 1,233.
  - The row also still reads REGISTERED / PENDING, so the program trials, the base-rate script and the catalog show
    R931 as pending. REV2-REVIEW finding 6 leaves the choice to the orchestrator at integration: an owner-approved
    `--allow registry/rounds.csv` correction of the row (DONE, NULL, 52), or keeping the row and relying on this file
    and F973-F979.
- **Not checked:**
  - a second source for the evaluation captures (REV2-DATA's ledger and month-window checks covered formation only);
  - the identity of the high-volume accounts (market makers or not);
  - the fees the top accounts paid, so L3's extra 4.5 bp is an assumption;
  - whether the reported pnl nets fees and funding.
- **Post-read corrections (REV2-REVIEW findings 1-6, 2026-12-23).** The fix step changed the following after the
  independent review:
  - the French summary's fee conclusion and the cost reading (finding 1);
  - the T4 primary count and its comparison with GMX (finding 2);
  - the "perp" label of the pnl (finding 3);
  - the BTC second source (finding 4);
  - the wording on the lookalike controls (finding 5);
  - a pointer to the orchestrator's choice on the round row (finding 6).

  No frozen number, verdict or forecast outcome changed, and nothing was rerun. The PREREG, its frozen inputs and
  `results/` are untouched.
  - The fix step recomputed the USD split of the top 100 from `results/t1_top100.csv`. It re-read a few pre-cut panel
    rows to confirm the reviewer's T4 values, with read-time filters and the frozen `t4_outcomes`.
  - The Sharpe split, the volume-decrease checks, the idle-account test and the `binance_1m` check are REV2-REVIEW's,
    and were not repeated.

## Next step
REV2-REVIEW: an independent review of look-ahead, survivorship, multiple testing and the data cut. Focus on:
- the Holm family and its direction rule;
- the BTC 1h provenance mismatch;
- the claim that no eligible address left the board.

A fill-based T2/T3 on Hyperliquid would need a new lane with its own id.
