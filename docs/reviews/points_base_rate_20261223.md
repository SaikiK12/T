# Points seasons on perp DEXs: did a hedged farm earn more than it paid? (R921, POINTS, 2026-12-23)

## Résumé pour le propriétaire

**La question.** De nombreuses plateformes de perps décentralisées paient leurs traders en « points », convertis
plus tard en jetons (le TGE). Un « farmeur » couvert (il trade sur la plateforme et neutralise le prix sur
Hyperliquid) paie des frais connus et petits ; la récompense est rare et parfois énorme. Est-ce que ça a payé plus
que ça n'a coûté, en moyenne, en comptant les perdants ?

**Comment.** Je n'ai pas choisi les gagnants. J'ai pris la liste figée dans le passé (archives Wayback de la page
« airdrops » de DefiLlama, mai 2024 et mars 2025) de toutes les plateformes de dérivés sans jeton et avec au moins
10 M$ de dépôts : 24 programmes. Pour chacun : la part du jeton donnée aux points (pages du protocole, empreinte
sha256), le prix 30 jours après le TGE, le volume total avant le TGE, et le coût d'un farm couvert : 10,4 pb (0,104 %)
par dollar tradé (frais 5 pb, couverture 4,5 pb, financement et capital immobilisé 0,9 pb). Plan figé avant de lire le
moindre prix.

**Résultat.**
- 11 programmes ont eu leur jeton avant octobre 2026. Ce qu'ils ont rendu par dollar de coût :
  - Hyperliquid 19 fois la mise ;
  - Aster 5,8 ; Avantis 4,8 ; Drift 2,3 ; Bluefin 1,4 ; MYX 1,2 ;
  - puis Zeta 0,33 ; Orderly 0,26 ; SynFutures 0,17 ; KiloEx 0,11 ; Paradex 0,03.
- Le programme « typique » (moyenne géométrique) rend 0,80 fois son coût. En ajoutant les 6 programmes jamais
  arrivés au jeton (Ethereal, Reya, 01, Wasabi, Surf, Blitz), il ne rend plus que 0,17 fois son coût.
- Verdict du test : NULL, aucun gain moyen démontré.
- Si vous aviez mis la même somme en frais sur les 17 programmes, vous auriez récupéré 2,1 fois la mise.
  Hyperliquid seul porte 54 % du total ; sans lui, le résultat tombe à 1,03, l'équilibre, avant impôts et avant les
  filtres anti-sybil qui excluent souvent les farmeurs.
- À frais doublés, même le cas favorable passe sous 1 (0,40 fois le coût pour le programme typique).

**Pour vous, en clair :** non. En moyenne, une fois les perdants comptés, farmer les points des nouvelles plateformes
de perps n'a pas rapporté plus que ça n'a coûté, sauf à être tombé sur Hyperliquid. Cela ressemble à un billet de
loterie, pas à un revenu. Fiscalité française : à la revente, le gain sur actifs numériques relève du régime des
particuliers (article 150 VH bis, flat tax de 31,4 %). Le BOFiP lu ne nomme pas les airdrops. Il dit qu'un actif dont
on ne peut pas justifier le prix d'achat est réputé acquis pour zéro : tout le prix de vente serait alors imposable.
À faire confirmer. Rien ne change : l'argent reste en cash.

## 1. Question and design
**H-POINTS** (M1244): across completed perp-DEX points programmes, the value delivered to points holders at TGE + 30
days, per dollar of what a hedged farm would have paid to earn those points, was above 1 on average. Lane
`experiments/x_points_v1`, PREREG `a165625c` (commit a9b5fdb53, frozen after counts-only power, before any price).

- **Point-in-time universe.** Wayback captures of `defillama.com/airdrops` (DefiLlama's list of tokenless protocols):
  - 2024-05-21 00:04 UTC, sha256 `483c0c28...`;
  - 2025-03-28 09:03 UTC, sha256 `3f1f4621...`.
  The universe is every protocol in category Derivatives with TVL of at least $10M in a capture: 24 programmes. The
  programmes that never paid stay in.
- **Facts.** The share to points users, the supply and the TGE day come from the protocol's docs, blog or newsletter
  where readable. Pages that answered 403 or 404 fell back to secondary sources, flagged. Each page has its URL, UTC
  time and sha256 in `data/points_20261223/fetch_log.jsonl`.
- **Prices.** coins.llama.fi point queries at TGE + 0, 30 and 90 days (12:00 UTC), all before 2026-10-01.
- **Volume.** Pre-TGE DefiLlama perp volume, from a Wayback capture of `api.llama.fi/overview/derivatives` taken
  2026-03-01. The capture holds no row after its date, so the cut is respected at request time.
- **Cost of a hedged farm per dollar of venue volume:**
  - venue taker fee: 5 bp default; Hyperliquid's docs give 4.5 bp;
  - Hyperliquid hedge: 4.5 bp taker;
  - drag: (2/3 x 1.13 + 1) / 2 = 0.88 bp, for 3x margin on both legs at the T-bill plus a 1 bp/day adverse funding
    spread, turned over daily.
  - Total 10.38 bp at 1x; 2x and 3x are reported.

## 2. Results (`experiments/x_points_v1/results/`)
| Programme | TGE | Reward, bp per $ of volume | r at 1x | r at 2x | r at 3x |
|---|---|---|---|---|---|
| Hyperliquid | 2024-11-29 | 188.8 | 19.11 | 9.56 | 6.37 |
| Aster | 2025-09-17 | 60.1 | 5.79 | 2.90 | 1.93 |
| Avantis | 2025-09-09 | 50.1 | 4.83 | 2.41 | 1.61 |
| Drift | 2024-05-16 | 24.1 | 2.32 | 1.16 | 0.77 |
| Bluefin | 2024-12-11 | 14.7 | 1.41 | 0.71 | 0.47 |
| MYX | 2025-05-06 | 12.4 | 1.20 | 0.60 | 0.40 |
| Zeta | 2024-06-27 | 3.4 | 0.33 | 0.16 | 0.11 |
| Orderly | 2024-08-26 | 2.7 | 0.26 | 0.13 | 0.09 |
| SynFutures | 2024-12-06 | 1.8 | 0.17 | 0.08 | 0.06 |
| KiloEx | 2025-03-27 | 1.1 | 0.11 | 0.05 | 0.04 |
| Paradex | 2026-03-05 | 0.3 | 0.027 | 0.013 | 0.009 |
| Ethereal, Reya, 01, Wasabi, Surf, Blitz | none by 2026-10-01 | 0 | 0 | 0 | 0 |

- **T1 (decisive), mean ln r with a 95% t bound by programme:**
  - C (censored), n 11: -0.22, CI -1.55..+1.10;
  - Z (reward 0), n 17: -1.77, CI -3.14..-0.40.
  - **NULL** by the frozen rule. PASS needs both lower bounds above 0. FAIL needs both upper bounds below 0, and C's
    upper bound is +1.10.
- **Cost multiples.**
  - 2x: C -0.91, Z -2.22.
  - 3x: C -1.31 (upper bound +0.003), Z -2.47.
- **Maker case** (both legs passive, 4.38 bp): C +0.65 (CI -0.68..+1.98), Z -1.21.
- **Horizons.** TGE + 0: C -0.27, Z -1.80. TGE + 90: C -0.58, Z -2.00.
- **The equal-cost book (M1304)**, the same dollar of cost in every programme:
  - C: mean r 3.23, bootstrap 95% lower bound 0.80, median 1.20;
  - Z: mean r 2.09, lower bound 0.44, median 0.17;
  - Hyperliquid carries 53.7% of the sum, and without it the Z mean is 1.03.
  This is the "large gains, small losses" shape the owner asked about. The average is set by one programme in 17, so
  it is a lottery's mean, not a base rate.
- **Crowding (M1305).** 2024 TGEs average -0.01 and 2025-26 TGEs -0.47. The difference of +0.45 has a Welch t of 0.35,
  so no decline can be detected at n 6 and 5.
- **What earned points.** Volume-only programmes +0.17 (n 4) against those that also scored OI, deposits or LP, -0.44
  (n 7).
- **Fee level.** Not informative (one fee read).
- **Primary-source-only subset.** -0.40 (n 6).
- **Forecasts at the freeze:**
  - F904 (T1 PASS, p 0.10) did not happen;
  - F905 (C point estimate above 0, p 0.35) did not happen;
  - F906 (best programme carries over half, p 0.65) happened, at 53.7%;
  - F907 (equal-cost book above 1 under Z, p 0.55) happened, at 2.09.
  No resolve row was written: the id block F904-F907 went to the four forecast rows (see the handoff).

## 3. Owner fit (T3, static facts)
- **Programmes live on 2026-12-23.** The C44 tracker (`perpdexairdrops.com`, read live, sha256 in the fetch log)
  lists 19: Lighter, Arcus, Decibel, RISEx, Reya, Antarctic, Perpl, LeverUp, Ethereal, Aster, Dreamcash, Hibachi,
  Nado, Ondo Perps, Pacifica, Paradex, Pear Protocol, StandX, Variational.
- **Access for a French resident.**
  - Lighter's terms exclude residents of the US, Canada, the UK, China, Russia, Ukraine, Turkey and sanctioned
    territories, and do not name France.
  - Paradex's terms exclude US and Canadian persons and sanctioned persons, and do not name France.
  - Not read: Aster's terms (404), Variational's (404), Ethereal's (an app shell with no text).
  - None of this is legal advice. MiCA status was not checked.
- **Tax.** BOFiP BOI-RPPM-PVBMC-30-20 (2019-09-02 version, read) covers digital-asset gains under article 150 VH bis:
  - a free acquisition (inheritance, gift) keeps the declared or real value as its acquisition price;
  - an asset whose acquisition price cannot be justified is deemed acquired at zero.
  - Airdrops are not named in the text read. A farm run as a habitual activity might fall under another regime (BNC);
    that was not read.
- **Capital locked.** A 3x two-leg farm turning over daily locks V / (30 x 3) per month of venue volume V: $11,100 per
  $1M of monthly volume, which costs $1,038 at 1x. A 2k-50k EUR stake (about $2,300-$58,000) therefore buys about
  $0.2M-$5.2M of monthly volume and pays about $210-$5,400 of costs a month for a lottery-shaped payoff.

## 4. What was not checked, and the next step
- **Generous to H-POINTS:** vesting is ignored, sybil filters are ignored, the whole airdrop is credited to traders,
  and the floor is ln 0.01.
- **Against H-POINTS:** the volume window starts at the first DefiLlama volume day (Hyperliquid's points began
  2023-11-01; Aster's history includes APX volume).
- **Fees:** only Hyperliquid's was read; Paradex's retail zero fee would double its tiny r.
- **Exclusions:** 4 TGE programmes with missing facts were excluded (Storm, Particle, Contango's option airdrop,
  Kinetix).
- **Sources:** 5 of the 11 rest partly on secondary sources.
- **Second price source:** HYPE -1.3%, ASTER +11.7%, AVNT +5.9% against coins.llama.fi.
- **Lighter** (LIT, 2025-12-30) is outside the frame: DefiLlama listed only "Lighter V1", a 0-TVL Dex, in both
  captures.
- **Next step.** Add a third frame date (a 2025-09 capture brings Lighter and later programmes in) and read every
  venue's fee page. The verdict can flip only if many more paying programmes join; at sd 2 the lane detects an average
  ratio of about 3.3x.
