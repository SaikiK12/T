# Hyperliquid's top traders from 26 archived leaderboard captures: do they keep winning, and does the GMX result hold on the owner's venue? (REVERSE-2 track, R931, 2026-12-23)

## Résumé pour le propriétaire

**La réponse à vos deux questions.**
1. **Les meilleurs traders d'Hyperliquid continuent-ils à gagner ? On ne peut pas le prouver.**
   - Les 100 comptes aux gains les plus réguliers de février à novembre 2025 ont encore gagné un peu en moyenne de
     novembre 2025 à septembre 2026 : leur ratio de Sharpe moyen vaut +0,71, et 71 des 100 ont fini l'année en gain.
   - Mais ce chiffre ne se distingue pas du hasard (z = 1,44, il faudrait au moins 2). Avec 95 % de confiance, leur
     vrai Sharpe moyen se situe entre -0,26 et +1,68. Le test ne confirme pas d'avantage, et il ne l'exclut pas non plus.
2. **La conclusion de GMX tient-elle sur Hyperliquid, votre plateforme ? En partie seulement.**
   - **Ce qui tient.**
     - Le verdict est le même : NUL sur les deux plateformes. Rien ne prouve que les meilleurs restent gagnants.
     - Sur les deux, les « meilleurs » font mieux que des traders qui leur ressemblaient (même volume, même taille,
       même activité) : +0,80 de Sharpe d'écart sur Hyperliquid (z = 3,18), +0,26 sur GMX (z = 3,75).
     - Partir de petit pour arriver en haut reste très rare.
   - **Ce qui ne tient pas.**
     - Sur GMX, les meilleurs ne gagnaient rien : Sharpe -0,08, avec une fourchette de -0,25 à +0,08. Sur
       Hyperliquid, le chiffre est positif (+0,71). Le test y est aussi environ 6 fois moins précis : il ne détecte de
       façon fiable qu'un Sharpe moyen d'au moins 1,41, contre 0,24 sur GMX. Sur Hyperliquid, on ne peut donc pas
       dire « ils ne gagnent pas », seulement « on ne sait pas ».
     - Sur GMX, les sosies perdaient beaucoup (-0,34). Sur Hyperliquid, ils sont à peu près à zéro (-0,08).
     - Sur GMX, le classement en dollars choisissait des traders qui perdaient ensuite (Sharpe -0,32, z = -3,11). Sur
       Hyperliquid, non : +0,38 (z = 0,86). Mais il ne choisit pas non plus de gagnants fiables.
   - **Ce qui n'a pas été vérifié.** Sur GMX, aucune copie ne battait le Livret A de façon fiable. Sur Hyperliquid, la
     copie n'a pas été testée.
3. **Ce que cela change pour vous : rien.** Il n'y a rien à copier. Votre argent reste au Livret A et dans le carry du
   labo.

**Ce qu'on a fait.**
- **La source.** Hyperliquid ne publie pas l'historique de son classement : la page du classement ne montre que les
  chiffres du jour. On a donc utilisé les 26 copies de cette page archivées par la Wayback Machine (archive.org),
  datées du 26 janvier 2025 au 14 septembre 2026, toutes avant le 1er octobre 2026. Chaque copie donne, pour chaque
  compte affiché, son gain cumulé, son volume échangé et la valeur du compte ce jour-là.
- **Le test, le même que sur GMX.**
  - On a gardé les 100 comptes aux gains les plus réguliers (ratio de Sharpe) entre le 27 février et le
    12 novembre 2025. Ils ont été choisis parmi les 4 899 comptes qui avaient échangé au moins 10 millions de dollars.
  - Chacun est comparé à 5 comptes qui lui ressemblaient sur cette période (volume, taille, activité).
  - On a ensuite regardé la suite, du 12 novembre 2025 au 14 septembre 2026.
  - Les règles ont été figées avant de regarder la suite, et le résultat a été lu une seule fois. Aucune donnée du
    1er octobre 2026 ou après n'a été lue.
- **Aucun perdant oublié.** Le classement garde tous les comptes qui ont échangé au moins 10 millions de dollars.
  Aucun des 4 899 comptes n'a disparu pendant l'année de test, donc le résultat ne vient pas d'un oubli des perdants.

**Hyperliquid face à GMX.**

| | GMX (R930) | Hyperliquid (R931) |
|---|---|---|
| Sélection, puis année de test | oct. 2024-sept. 2025, puis oct. 2025-sept. 2026 | fév.-nov. 2025, puis nov. 2025-sept. 2026 |
| Mesures pendant l'année de test | 52 semaines | 12 copies du classement (11 intervalles de 2 à 85 jours) |
| Sharpe moyen des 100 meilleurs l'année suivante | -0,08 (z = -0,96) | +0,71 (z = 1,44) |
| Fourchette à 95 % | -0,25 à +0,08 | -0,26 à +1,68 |
| Plus petit Sharpe que le test détecte 8 fois sur 10 | 0,24 | 1,41 |
| Comptes du top 100 en gain l'année suivante | 28 | 71 |
| Sosies (même volume, même taille, même activité) | -0,34 : ils perdent | -0,08 : à peu près zéro |
| Écart entre les meilleurs et leurs sosies | +0,26 (z = 3,75) | +0,80 (z = 3,18) |
| Verdict | NUL | NUL |
| Top 100 du classement en dollars, Sharpe l'année suivante | -0,32 (z = -3,11) : des perdants | +0,38 (z = 0,86) : ni perdants, ni gagnants fiables |
| Part du top 100 qui a arrêté de trader | 39 % | 11 % |
| Copie à vos frais, après impôt, contre le Livret A | aucune ne le bat de façon fiable | non testée |
| De 1 000 $ ou moins au top 1 % des gains | 9 sur 126 675 (1 sur 14 000) | 3 sur 12 445 (1 sur 4 100) |

Les deux dernières lignes ne se comparent pas directement : les petits comptes ne sont pas définis de la même façon
(voir plus bas).

**Ce qui est nouveau sur Hyperliquid.**
- **La régularité se maintient un peu.** Sur l'ensemble des 4 899 comptes, ceux qui étaient réguliers pendant la
  sélection le sont restés plus que les autres (corrélation des rangs 0,29, très nette : z = 6,61). C'est le résultat
  le plus solide de ce volet, mais il ne garantit pas un gain.
- **Les comptes plus proches de votre taille.** Parmi les comptes qui valaient 100 000 $ ou moins pendant la
  sélection, les 100 plus réguliers font +0,27 de Sharpe l'année suivante, sans plus de preuve (z = 0,67).

**Les frais.**
- Vous paieriez 0,045 % par ordre (le niveau de base d'Hyperliquid, sans remise), soit 4,5 centimes pour 100 dollars
  échangés.
- Les 100 ont gagné 41,6 millions de dollars sur l'année de test, pour 296 milliards de dollars échangés. Cela fait
  1,4 centime pour 100 dollars, moins que vos frais. Mais ce chiffre moyen trompe.
  - **10 comptes géants font 99 % de ce volume.** Ils ont gagné 20,1 millions, soit 0,7 centime pour 100 dollars.
    Avec vos frais en plus, ils perdraient environ 112 millions. On ne sait pas qui ils sont.
  - **Les 90 autres** ont gagné 21,4 millions pour 2,8 milliards échangés, soit 77 centimes pour 100 dollars. Avec vos
    frais en plus, ils gardent 20,2 millions (18,9 millions avec 0,09 % de frais en plus), et leur Sharpe moyen passe
    de 0,63 à 0,49.
- Ce découpage a été fait après la lecture du résultat : c'est une description, pas un test. Et on n'a pas vu les
  frais que ces comptes ont réellement payés, donc ajouter 0,045 % est une hypothèse.
- **Pour 90 des 100, ce ne sont donc pas les frais qui vous séparent d'eux.** Ce qui manque, c'est la preuve que leurs
  gains durent, et un test de copie.

**Partir de petit pour arriver en haut ?**
- **Le chiffre retenu.** Sur 12 445 comptes à 1 000 $ ou moins le 12 novembre 2025, 3 (0,024 %, environ 1 sur 4 100)
  étaient dans le top 1 % des gains en septembre 2026.
  - Ce n'étaient pas des débutants : ils avaient déjà échangé 108 millions de dollars en médiane. « Petit » veut dire
    ici peu d'argent sur ce compte ce jour-là, pas un nouveau compte.
  - 236 des 252 places du top 1 % sont allées à des comptes qui avaient déjà plus d'un million de dollars au départ.
- **Un chiffre écarté.** Une autre cohorte (13 335 petits comptes du 26 janvier 2025) donnait aussi 3 réussites. Mais
  2 sont des erreurs de mesure : cette copie-là du classement ne compte que les gains sur les contrats perpétuels,
  alors que les suivantes y ajoutent souvent les gains spot (achat et vente de jetons). Mesuré de la même façon au
  début et à la fin, l'un des deux a en fait perdu environ 1 million de dollars. Ce chiffre n'est donc pas retenu.
- **L'illusion du survivant.** Si l'on ne regarde que les comptes encore visibles à la fin, la part des petits comptes
  arrivés à 100 000 $ passe de 0,78 % à 3,15 %, 4 fois plus. Sur GMX, l'illusion multipliait le taux par 16,5.
- **Face à GMX.** Sur GMX, 9 sur 126 675 petits comptes (environ 1 sur 14 000) sont entrés dans le top 1 %. Mais sur
  GMX, la cohorte comptait de nouveaux comptes petits pendant leurs trois premiers mois. Sur Hyperliquid, elle compte
  des comptes petits un jour donné, souvent anciens et très actifs. Les deux chiffres ne mesurent pas la même chose.
  Sur les deux plateformes, c'est rare.

**Limites.**
- **Une seule année de test, pendant une baisse.** Le bitcoin est passé d'environ 101 500 $ à 77 600 $. C'est
  presque la même année que le test de GMX.
- **Les gains sont ceux que le classement affiche.** Pour beaucoup de comptes, ils comprennent aussi les gains spot,
  pas seulement ceux sur les contrats perpétuels. On n'a pas vérifié qu'ils déduisent tous les frais et financements.
- **On n'a pas vu les transactions elles-mêmes.** On ne sait donc pas quelle stratégie suivent ces traders sur
  Hyperliquid, ni si on pourrait les copier.

**Ce que cela change pour vous.**
- **Rien à copier.** Votre argent reste au Livret A (1,70 %/an net, soit 170 € par an sur 10 000 €) et dans le carry
  du labo. Ce travail n'ajoute aucune stratégie à essayer.
- **Méfiez-vous des classements.** Sur GMX, le classement en dollars choisissait des perdants. Sur Hyperliquid, il ne
  choisit pas de gagnants fiables.
- **La suite possible, dans un nouveau test.** Récupérer les transactions des 90 comptes « ordinaires » du top 100,
  avant le 1er octobre 2026, et tester une copie avec une heure de retard à vos frais. C'est la principale question
  que ce volet laisse ouverte pour vous.

---

## 1. Question and scope
- **Owner's question (2026-12-23).** On the known platforms, look at the top traders and work out from their public
  trades what they do, whether a person without their fee tier, latency or capital could reproduce it, and whether
  some grew from a small account.
- **What the first track found.** The REVERSE track answered on GMX v2
  ([`rev_top_traders_20261223.md`](rev_top_traders_20261223.md), R930, merged in #184):
  - the GMX top 100, chosen on 2024-10..2025-09, did not keep winning in 2025-10..2026-09 (mean Sharpe -0.08), though
    they lost less than matched lookalikes (z 3.75);
  - the USD-pnl leaderboard picked later losers (z -3.1);
  - no copied strategy beat the after-tax Livret A reliably;
  - 9 of 126,675 small starters reached the top 1%.
- **This track.** REVERSE-2 cross-checks T1 (persistence), the dollar-leaderboard view and T4 (small to top) on
  Hyperliquid, the owner's venue. Hyperliquid is the lab's fee reference (tier 0: 4.5 bp taker, 1.5 bp maker) and one
  leg of its Kraken + Hyperliquid carry (R510).
  - It ran in five steps: REV2-DATA, REV2-PREREG, REV2-READ, REV2-REVIEW (with its fix part) and REV2-REPORT (this
    page).
  - The lane is [`experiments/x_revhl_v1`](../../experiments/x_revhl_v1/FINDINGS.md), R931, verdict NULL. 52 of the
    1,285 planned trials ran.
- **The owner's bar.** The same as on GMX:
  - Hyperliquid tier-0 taker costs, 4.5 bp per side, with no rebate;
  - a latency of seconds to minutes;
  - the 31.4% flat tax on gains;
  - the Livret A at 1.70%/yr tax-free ([`eur_base_20261223.md`](eur_base_20261223.md)), cash at 1.13 bp/day and the
    stake bar at 1.52 bp/day ([`yields_20261203.md`](yields_20261203.md)).
- **Data cut.** No venue row at or after 2026-10-01 was requested or read. No current leaderboard or copy-trading page
  was used to select or score anyone.

## 2. Data and design
- **Source.** Hyperliquid's info API has no leaderboard request, and `stats-data.hyperliquid.xyz/Mainnet/leaderboard`
  shows today's ranking only (M065). REV-MAP ([`rev_map_20261223.md`](rev_map_20261223.md)) found 26 Wayback captures
  of that page dated before the cut. REV2-DATA collected all 26, 2025-01-26..2026-09-14
  ([`docs/provenance/rev_hl_20261223.json`](../provenance/rev_hl_20261223.json), combined sha256 314c930d…).
  - The CDX listing was bounded with `to=20260930235959`. Each capture was requested at its exact `id_` timestamp,
    with redirects refused.
  - Memento-Datetime equals the requested timestamp on 26 of 26, and the body's SHA-1 equals the CDX digest on 26 of
    26. The 67 responses are logged with URL, time and sha256 in `data/rev_hl_20261223/manifest.jsonl`.
  - Each capture lists every account on the board with its account value and its day, week, month and allTime pnl
    and volume. The board keeps accounts with at least 100k USD of account value or 10M USD of cumulative volume
    (inferred by REV2-DATA, undocumented).
- **Checks against a second source (formation captures).**
  - Hyperliquid's own ledger (`userNonFundingLedgerUpdates`, 40 addresses, endTime 2025-07-08) shows that the pnl
    excludes deposits, withdrawals and transfers. 10 of 10 addresses without an implied flow had no ledger flow, and
    19 of 30 with one matched it within max(10 USD, 1%).
  - Hyperliquid's own month pnl at 2025-08-04 against the change in cumulative pnl over about the same 30 days:
    Spearman 0.86 on 17,738 accounts.
- **Windows.** They were fixed by calendar rules in REV2-DATA, before any evaluation statistic:

  | Segment | From | To | Days | Nodes |
  |---|---|---|---|---|
  | pre (T4 snapshot) | 2025-01-26 03:43Z | 2025-02-27 08:43Z | 32.2 | 2 |
  | formation | 2025-02-27 08:43Z | 2025-11-12 21:57Z | 258.6 | 9 (8 sub-periods) |
  | evaluation | 2025-11-12 21:57Z | 2026-09-14 03:19Z | 305.2 | 12 (11 sub-periods, 1.9 to 84.7 days) |

- **Freeze.** [`PREREG.md`](../../experiments/x_revhl_v1/PREREG.md) (sha256 def25bad…) was frozen in commit
  0d59e99ef, with forecasts F966-F972 in the same commit. The power section used formation rows only.
- **Read.** It ran once, at 2026-12-23T22:50:55Z, with `scripts/run_x_revhl.py read`. The read code was committed
  before it, in 61b4e48cf. The PREREG's sha256 table matched on 13 of 13 rows, and all 80 data files matched their
  provenance.
- **How the design differs from GMX's.**

  | | GMX (R930) | Hyperliquid (R931) |
  |---|---|---|
  | Source | complete on-chain record per account | 26 archived leaderboard captures |
  | pnl | weekly, net of the fees, impact, borrowing and funding each account paid | change in the leaderboard's allTime pnl between captures, which includes spot pnl for many accounts; fees paid not observed |
  | Universe | 4,935 accounts with at least 8 active formation weeks | 4,899 addresses at all 9 formation nodes, with at least 10M USD of volume at the boundary and 4 of 8 active sub-periods |
  | Formation score | weekly mark-to-market t | annualized Sharpe of node-to-node pnl on uneven sub-periods |
  | Evaluation periods | 52 weeks | 11 sub-periods |
  | Standard errors | moving-block bootstrap of weeks (block 4) | iid bootstrap of the 11 sub-periods, scaled by sqrt(11/10) |
  | Losers kept | every account; no record counts as 0 | none of the 4,899 left the board |
  | Cost stress (L3) | each account's paid costs x2 and x3 | an assumed extra 4.5 bp and 9 bp of volume |
  | Small-start cohort (T4) | new accounts, capital <= 1,000 USD in their first 3 months | account value <= 1,000 USD on one date (not new accounts) |
  | Fills, cloning, copy (T2/T3) | run | not run |

## 3. Do Hyperliquid's top traders keep winning? (T1, decisive: NULL)
- **Top group.** The 100 addresses with the best formation Sharpe among the 4,899 eligible.
- **Controls.** The 5 nearest addresses for each, by Mahalanobis distance on log volume, log capital scale (median
  account value over the 9 nodes) and active sub-periods. They come from the 4,649 eligible addresses outside the
  top 250 (453 distinct controls). The largest standardized mean difference is 0.014.
- **Outcome.** Each address's annualized Sharpe of node-to-node pnl over the 11 evaluation sub-periods.
- **Rule.** PASS needs TOP > 0 with z >= 2 and DIFF > 0 with z >= 2 (intersection-union). The standard errors come
  from 2,000 bootstrap draws (seed 20261223).

| Group | TOP | CTRL | DIFF | z TOP | z DIFF |
|---|---|---|---|---|---|
| **Primary, top 100** | **+0.713** | **-0.083** | **+0.796** | **1.44** | **3.18** |
| L1 top 50 | +0.652 | -0.075 | +0.727 | 1.38 | 1.69 |
| L1 top 250 | +0.534 | -0.050 | +0.584 | 1.09 | 3.14 |
| L3 costs 2x (+4.5 bp of volume) | +0.127 | -0.311 | +0.438 | 0.25 | 2.26 |
| L3 costs 3x (+9 bp of volume) | -0.118 | -0.504 | +0.386 | -0.24 | 1.88 |
| L4 retail size (capital scale <= 100k USD, 2,760 addresses) | +0.273 | -0.404 | +0.676 | 0.67 | 2.42 |
| L7 worst case (absent addresses book minus their last value) | +0.713 | -0.083 | +0.796 | 1.44 | 3.18 |
| L10 without the 5 best evaluation Sharpes (95) | +0.493 | -0.100 | +0.593 | 0.97 | 2.74 |
| *GMX R930 primary, for comparison* | *-0.081* | *-0.339* | *+0.258* | *-0.96* | *+3.75* |

Source: `experiments/x_revhl_v1/results/t1.json` and FINDINGS; the GMX row is from
[`experiments/x_revtop_v1/FINDINGS.md`](../../experiments/x_revtop_v1/FINDINGS.md).

- **Verdict: NULL.** TOP fails its part (z 1.44) and DIFF passes its part (z 3.18). No address was absent from the end
  capture, so the DATA_GAP rule did not apply and the worst case equals the primary.
- **Power: this NULL says much less than GMX's.**
  - The primary standard errors are 0.495 (TOP), 0.597 (CTRL) and 0.250 (DIFF).
  - MDE80 at the realized standard errors, (2.0 + 0.84) x se, is 1.41 for TOP and 0.71 for DIFF. The 95% interval of
    TOP is -0.26 to +1.68.
  - On GMX, the same formula at the realized se of TOP (0.085) gives an MDE80 of 0.24 and an interval of -0.25 to
    +0.08. These two GMX values were computed for this page from `experiments/x_revtop_v1/results/t1.json`
    (`primary.se_top` 0.0847); the GMX PREREG planned 0.41.
  - So the Hyperliquid standard error is about 5.8 times GMX's. GMX's 95% interval excludes a mean Sharpe above
    +0.08. Hyperliquid's excludes only a mean above about 1.7, and a top group with a true mean of 1 would pass the TOP
    part only about half the time (P(z >= 2) = 0.51).
- **What holds from GMX, and what does not.**
  - Holds: the verdict, and the selection effect. On both venues the formation top group beats matched lookalikes
    (z 3.18 and 3.75), and its own mean is not distinguishable from zero.
  - Differs: the point estimate is positive here (+0.71 against -0.08). The lookalikes are about flat (CTRL -0.083,
    z -0.14; L2 controls -0.8%/yr, t -0.02; L5 controls +19.8M USD), where on GMX they lost (CTRL -0.339, L2 -47.7%/yr).
    The dollar leaderboard does not pick later losers (section 4).
- **L2, money view.** The equal-weight sub-period return on account value, clipped at ±100% per sub-period, as a simple
  annualized sum:
  - top: +61.7%/yr (drift t 1.23); controls: -0.8%/yr (t -0.02); difference: +62.5%/yr (t 3.44; Holm 0.079, so not
    significant after Holm);
  - on GMX: top +10.5%/yr (NW t 0.65), controls -47.7%/yr, difference +58.2%/yr (t 3.49).

  The two differences are about the same size. They come from opposite places: on GMX the controls lost, here the top
  gained (not significantly). The PREREG's MDE80 for L2 is 118%/yr, so L2 is a label only. Account value counts spot
  tokens, vault equity and staking, so it is an approximate capital.
- **L5, USD totals at 1x.** The top 100 made +41,572,289 USD and their controls +19,765,343 (the mean of 5, summed).
  The median top address made +27,791, and 71 of the 100 made a profit. On GMX: +100,281 USD, -579,435, a median of 0,
  and 28 of 100.
- **L6, individual skill (label).** BH at q = 0.10 finds 3 of 100. Barras-Scaillet-Wermers over the 4,899: pi0 0.73,
  skilled 4.8%, unskilled 16.7%. On GMX: 0 of 100, pi0 1.00, skilled 0.0%. The 11 sub-periods share market moves, so
  these per-address tests are correlated.
- **L7, attrition.** All 4,899 eligible addresses are present at all 12 evaluation nodes. 11% of the top 100 and 7.9%
  of the distinct controls had no evaluation volume; they stayed on the board and count as idle. On GMX, 39% of the
  top 100 and 44% of the controls had no evaluation activity.
- **L8, BTC beta.** L2's difference on BTC's sub-period return (GLS): alpha +58.8%/yr (t 3.36; Holm 0.10) and beta
  -0.14 (t -1.41).
- **L11, rank persistence.** The Spearman correlation of the formation score with the evaluation Sharpe over all 4,899
  addresses is 0.293 (se 0.044, z 6.61; Holm 5.5e-10). This is the lane's strongest result: steadier formation pnl
  went with steadier evaluation pnl across the whole universe. It does not say that the top group earns. GMX had no
  such label.
- **Multiple testing.** Holm over the 29 label statistics of `results/t1.json`, one-sided in the direction of each
  sign, leaves 3 significant at the 0.02275 bar: L11, L7's worst-case DIFF (0.021, equal to the primary DIFF) and L1
  top 250's DIFF (0.0227). REV2-REVIEW checked that a fixed direction gives the same adjusted p for these three. The
  program holds 9,790,378 trials (`registry.program_trials()`, counting R931 at its planned 1,285). Nothing here is a
  money signal.

## 4. Does the dollar leaderboard pick later losers? (L9 views, labels)
The owner would see a dollar ranking on the venue's page, so the lane tested three dollar views. Each is the top 100
by a USD pnl measure known at the boundary, against 5 matched controls each, with the same outcome as T1.

| View | Overlap with the T1 top 100 | TOP | CTRL | DIFF | z TOP | z DIFF |
|---|---|---|---|---|---|---|
| L9: formation-window USD pnl | 7 | +0.383 | -0.158 | +0.541 | 0.86 | 1.60 |
| L9b: the boundary capture's allTime pnl, the page's default view | 6 | +0.356 | +0.043 | +0.313 | 0.73 | 0.75 |
| L9c: the boundary capture's month pnl | 6 | +0.679 | -0.057 | +0.736 | 1.99 | 0.76 |
| *GMX R930 L9: formation USD pnl* | *13* | *-0.324* | *-0.127* | *-0.196* | *-3.11* | *-1.50* |

- None of the three Hyperliquid views is significant after Holm (L9c's TOP: Holm 0.44; L9's DIFF: 0.88).
- **The GMX result does not replicate.** On GMX, the dollar top 100 lost the next year (z -3.11; Holm 0.006). On
  Hyperliquid, the dollar views are positive and not significant. They picked neither later losers nor reliable
  winners. F969 (L9 TOP < 0, p 0.60) resolved 0.

## 5. Fees and costs at 1x, 2x and 3x
The captures do not show the fees each account paid, and whether the reported pnl nets every fee was not checked. So
the cost levels subtract 4.5 bp of volume once (2x) and twice (3x) from the reported pnl. This is an assumption: for an
account that already paid a tier-0 taker fee, the 2x level counts that fee twice. The 2x and 3x levels are therefore a stress
test of the reported pnl, not a measured fee gap between a retail taker and these accounts.

| Measure | 1x | 2x | 3x |
|---|---|---|---|
| T1 TOP (mean Sharpe) | +0.713 | +0.127 | -0.118 |
| T1 DIFF | +0.796 | +0.438 | +0.386 |
| L2 top, %/yr (t) | +61.7 (1.23) | +19.9 (0.42) | -5.7 (-0.13) |
| L2 top, bp/day (simple: %/yr / 365) | +16.9 | +5.5 | -1.6 |
| L2 difference, %/yr (t) | +62.5 (3.44) | +42.6 (2.87) | +34.2 (2.50) |
| L5 top total, USD | +41.6M | -91.6M | -224.7M |
| L5, the 10 highest-volume top addresses, USD (post hoc) | +20.1M | -111.8M | -243.6M |
| L5, the other 90 top addresses, USD (post hoc) | +21.4M | +20.2M | +18.9M |
| Mean Sharpe of the other 90 (post hoc, REV2-REVIEW) | +0.63 | +0.49 | +0.34 |

- **Where the flip comes from (post hoc descriptive, not a test).**
  - The top 100 traded about 295.9B USD over the evaluation, and their pnl was 1.41 bp of that volume.
  - The 10 highest-volume addresses traded 293.1B of it (99.06%) and earned +20.1M, about 0.7 bp per USD. They were
    not identified; none has a display name.
  - The other 90 earned +21.4M on 2.78B USD, about 77 bp per USD. Their median pnl falls from about 9,800 to
    3,600 USD at 2x.
  - So the whole flip of the USD total, from +41.6M to -91.6M, comes from the 10. In Sharpe terms, 0.46 of the 0.59
    drop of TOP from 1x to 2x comes from them (REV2-REVIEW's recomputation, after the read).
  - The USD figures are arithmetic on `results/t1_top100.csv` (`eval_pnl`, `eval_volume`), recomputed in the fix step.
- **Hurdles.** L2's top at 1x (+16.9 bp/day) and 2x (+5.5 bp/day) is above cash (1.13 bp/day) and the stake bar
  (1.52 bp/day), and below 0 at 3x. But its t is 1.23 at 1x, and it is the traders' own return on their own accounts.
  It is not a strategy the owner could run, so it is not compared with the after-tax Livret A. No copy was tested.

## 6. From small to top (T4, label)
TOP is the top 1% of the pnl gain between the start and the end capture (2026-09-14), among the start addresses present
at the end. LARGE is an account value of at least 100,000 USD at the end. Every small start (account value at most
1,000 USD) is in the denominator. Wilson 95% intervals in brackets.

| Cohort | Small starts | Present at the end | TOP | P(TOP given small) | LARGE |
|---|---|---|---|---|---|
| **Replication, the base rate: 2025-11-12 -> 2026-09-14** | 12,445 | 12,445 (100%) | 3 of 252 slots | **0.0241% (0.0082-0.0709%)** | 183 = 1.47% (1.27-1.70%) |
| Primary: 2025-01-26 -> 2026-09-14 (TOP not reliable) | 13,335 | 3,300 (24.7%) | 3 of 149 slots, only 1 clean | not reliable | 104 = 0.78% (0.64-0.94%) |

- **The replication is the base rate.** It uses allTime pnl at both ends, and no address on the board had a
  cumulative-volume decrease during evaluation, so it is clean.
  - All 3 hits sit in the most active stratum (month volume above the median of 677,859 USD): 3 of 2,009, 0.149%
    (0.051-0.438%).
  - Their median cumulative volume was 108M USD, against 26M for all small starts. They were experienced high-volume
    traders who held little in that account on that date.
  - 236 of the 252 TOP slots went to addresses that started above 1M USD (16.4% of that band). A top-1% USD gain mostly
    needs a large account.
- **The primary TOP count is not reliable (REV2-REVIEW finding 2).**
  - The frozen gain subtracts the 2025-01-26 snapshot's perp-only pnl from an end allTime pnl that includes spot pnl
    for many accounts.
  - Two of the three hits are artefacts of that mix. `0xa4f76156…` lost 998,991 USD measured on one field.
    `0x7e4e766d…` gained +5,837,624, below the 11,471,117 threshold.
  - The genuine hit, `0xd2822324…`, already held 5,553,555 USD on 2025-02-27, so it did not grow from a small balance.
  - The frozen rule is unchanged and T4 is a label, so no new lane was opened. F977 (P(TOP given small) < 0.10%)
    keeps its outcome of 1, because any count up to 13 of 13,335 satisfies it.
- **Survivorship.** In the primary cohort, counting only the accounts still on the board at the end inflates the
  LARGE rate 4.0 times (3.15% against 0.78%); the field mix does not touch LARGE. Three quarters of the small starts
  were off the board at the end. The board keeps only accounts with 100k USD of value or 10M USD of volume, so "off the
  board" does not mean the account was closed.
- **Against GMX: no comparison.** GMX gave 9 of 126,675 (0.0071%, about 1 in 14,000), with a survivor-only inflation
  of 16.5 times. Its cohort counted new accounts whose capital stayed at most 1,000 USD in their first 3 calendar
  months (`experiments/x_revtop_v1/PREREG.md:207-208`). Hyperliquid's clean rate counts accounts small on one date,
  each with at least 10M USD of volume. The cohorts measure different things, so FINDINGS withdrew the comparison.
  Both venues agree only that reaching the top 1% from a small balance is rare.

## 7. What they do, and whether a retail trader can copy them (T2/T3: not run)
- **Not run.** T2 (cloning against R930's rule library) and T3 (a 1-hour-delayed retail copy at 4.5 bp per side,
  after tax, against the Livret A) were optional labels. The decision not to run them was taken before the read, for
  the unit's time limit, as the PREREG allows. No fills or candles were fetched, no info API request was made at the
  read, and their trials are not counted. M1337 and M1338 are UNTESTED.
- **What this leaves open.** This track says nothing about which strategies Hyperliquid's top traders run or what
  they predicted. In particular, it cannot check what GMX could not: market making, maker rebates and fee tiers, which
  exist on Hyperliquid's order book.
- **The only proxy (not a copy test).** As reported, a retail copier's 4.5 bp per trade would erase the margin of the
  10 giant accounts (about 0.7 bp per USD), not that of the other 90 (about 77 bp; section 5). Whether a delayed copy
  of the 90 keeps any of it was not tested.
- **A follow-up would be a new lane with a new id.** `userFillsByTime` keeps only the 10,000 most recent fills of an
  address, so fills before the cut are complete only for low-frequency traders, and which traders those are depends on
  activity after the cut. A follow-up must disclose that availability bias.

## 8. Forecasts (written at the freeze)
| Id | Event | p | Outcome | Resolve row |
|---|---|---|---|---|
| F966 | T1 PASS | 0.11 | 0 (NULL) | F973 |
| F967 | TOP > 0 | 0.55 | 1 (+0.713) | F974 |
| F968 | DIFF > 0 | 0.62 | 1 (+0.796) | F975 |
| F969 | L9 TOP < 0 | 0.60 | 0 (+0.383) | F976 |
| F970 | P(TOP given small start) < 0.10% | 0.65 | 1 (0.0225% as computed; stands, see section 6) | F977 |
| F971 | At most half of the 13,335 small starts present at the end | 0.55 | 1 (3,300, 24.7%) | F978 |
| F972 | At least 5 BH discoveries at q = 0.10 | 0.40 | 0 (3) | F979 |

The Brier score of these 7 forecasts is 0.172.

## 9. Independent review and how its findings were handled
- **Verdict.** REV2-REVIEW returned CHANGES_REQUESTED, with 2 blocking and 4 non-blocking findings (report and fix
  record: `campaign/handoffs/REV2-REVIEW.md`).
- **What held.** The T1 NULL, the freeze order, the data cut (requests and reads), the look-ahead checks and T1's
  survivorship control all held.
- **Fixed before this page, in commit a55d7f262** (FINDINGS and two `registry/methods.csv` notes only; no rerun, and
  no verdict or forecast outcome changed):
  1. **BLOCKING, the fee conclusion rested on 10 accounts.** FINDINGS now gives the 10/90 split (section 5), says the
     10 are not identified, and states the extra 4.5 bp as an assumption. The M1338 note is corrected.
  2. **BLOCKING, T4's primary gain mixed two pnl fields.** FINDINGS has an impact note naming the two artefacts. The
     base rate is now the replication's, the GMX comparison is withdrawn, and the affected primary results are marked.
     The M1336 note is corrected.
  3. **The "perp" pnl includes spot pnl.** Relabelled as the leaderboard's allTime pnl. REV2-DATA's 306/388 test is
     disclosed as a selection that assumes the answer. T1 is consistent, because it compares the same field at every
     node.
  4. **The BTC second source.** Both pool BTCUSDT files (`data/klines_1h` and `data/klines_1m`) fail their provenance
     records; both were rewritten on 2026-12-21. The reviewer matched the 12 node closes on 12 of 12 against the
     provenance-matched `data/binance_1m` monthly zips, so L8's inputs are right.
  5. **The controls.** Reworded: the lookalikes were about flat, not losing as on GMX.
  6. **R931's round row, for the orchestrator.** It still reads REGISTERED / PENDING with 1,285 trials, though 52 ran
     (section 11).
- **Also found while writing this page (not changed here).**
  - The method texts of M1334 and M1336 in `registry/methods.csv` still describe the outcome as "perp pnl", which
    finding 3 relabelled in FINDINGS. The frozen docstrings in `lab/revhl.py:12-14` and `scripts/rev_hl_fetch.py` say
    the same and cannot change.
  - FINDINGS' last section, "Next step", still names REV2-REVIEW as the next step.
  - No number or verdict depends on either.

## 10. Limits and what was not checked
- **Scope.** Hyperliquid's public leaderboard only: 26 captures, one evaluation year (305 days, 11 sub-periods of 1.9
  to 84.7 days).
- **One falling year, nearly the GMX one.** BTC's 1h close went from 101,495 USD at the boundary to 77,584 at the end,
  with a low of 60,522 at the 2026-06-27 node. The Hyperliquid formation window shares 2025-10-01..11-12 with GMX's
  evaluation window, including the 2025-10-10 crash, and the Hyperliquid evaluation lies inside GMX's. So the two
  tracks are two looks at nearly the same market year, not two independent years.
- **The pnl.** It is the leaderboard's allTime pnl, which includes spot pnl for many accounts. Whether it nets every
  fee, rebate and funding payment was not checked. Account value includes spot tokens, vault equity and staking.
- **Who the accounts are.** Vaults, sub-accounts and system accounts stay in the universe, since no point-in-time flag
  exists. The 10 giant accounts were not identified, so whether they are market makers is unknown.
- **Not checked:**
  - a second source for the evaluation captures (the ledger and month-window checks covered formation only);
  - the fees the top accounts paid, so L3's extra 4.5 bp is an assumption;
  - any fill, markout or copy (T2/T3 not run);
  - price impact at a 50k EUR size, and the EUR/USD effect on a EUR stake.

## 11. What it changes
- **For the owner.** Nothing to copy. Real money stays in cash and in the lab's carry, and no lane is added to the
  forward queue.
- **For the lab.**
  - **GMX's "top traders do not keep winning" holds on Hyperliquid only as "not proven".** The Hyperliquid test is
    about 5.8 times less precise, and its point estimate is positive (+0.71). It cannot rule out a moderate skill
    that GMX's test would have seen.
  - **The selection effect replicates.** A formation ranking on steadiness beats matched lookalikes on both venues
    (z 3.75 and 3.18). Across Hyperliquid's whole universe, steadiness persists (Spearman 0.29, z 6.61).
  - **"The dollar leaderboard picks losers" does not replicate.** On Hyperliquid, the dollar views pick neither losers
    nor reliable winners. Whether the difference comes from the venue, the design or the formation window is not
    known.
  - **Fees are not the binding limit for most of the top group.** The 1.4 bp average margin comes from 10 giant
    accounts. The other 90's margin of about 77 bp per USD survives an extra retail fee as reported. The open
    question for them is persistence and a copy test.
  - **M065** (Hyperliquid top-trader persistence and mirror) moves from BLOCKED to PARTIAL: persistence is tested,
    and the mirror is not.
- **Items for the orchestrator.**
  - **R931's round row.** It reads REGISTERED / PENDING with 1,285 trials, of which 52 ran, so
    `registry.program_trials()`, the base-rate script and the catalog show R931 as pending and overstate it by 1,233
    trials. `rounds.csv` is append-only, and this page did not touch it. The options are an owner-approved
    `--allow registry/rounds.csv` correction of the row (DONE, NULL, 52), or keeping the row and relying on FINDINGS
    and F973-F979. Later tracks should append the round row at the read, as R930 did.
  - **Pool BTC files.** `data/klines_1h/BTCUSDT.parquet` and `data/klines_1m/BTCUSDT.parquet` were rewritten on
    2026-12-21 and no longer match `docs/provenance/klines_1h.json` and `klines_1m.json`. Any lane that verifies those
    folders will refuse them. This lane did not cause it.
  - **A follow-up lane (new id), if wanted.** A fill-based T2/T3 on the 90 non-giant top-100 accounts, with the
    availability bias of the 10,000-fill cap disclosed (section 7).

## 12. Records
- **Ids used (this track's whole allocation).**
  - R931;
  - F966-F972, with resolve rows F973-F979;
  - M1334-M1336 (TESTED) and M1337-M1338 (UNTESTED); M065 updated to PARTIAL.
- **Ids returned unused.** None from this track's allocation. R932-R938, F980-F999 and M1339-M1348 of the REVERSE
  block were never assigned to it.
- **Commits on `kiro/rev2-hl`.**

  | Commit | Step |
  |---|---|
  | 75288d0cc | REV2-DATA |
  | 0d59e99ef | freeze |
  | 61b4e48cf | read code |
  | 0d01a1d80 | read |
  | a55d7f262 | review fix |
  | this page | REV2-REPORT |

- **Code.**
  - `lab/revhl.py` and `lab/revhltop.py` (both frozen);
  - `scripts/rev_hl_fetch.py`, `scripts/x_revhl_power.py` and `scripts/run_x_revhl.py`.
- **Known-answer tests.** `tests/test_revhl.py` (5), `tests/test_revhltop.py` (20) and `tests/test_run_x_revhl.py` (7).
- **Data.** `data/rev_hl_20261223` (232 MB, 80 files), linked into the pool with its provenance record.
- **Reproduce:**
  ```
  PY=.venv/bin/python
  $PY -m unittest tests.test_revhl tests.test_revhltop tests.test_run_x_revhl
  $PY scripts/run_x_revhl.py read    # refuses: results/.read_started exists (the read ran once)
  ```
