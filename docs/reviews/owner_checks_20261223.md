# Les contrôles du propriétaire : ce que les documents publics répondent déjà, et l'écran à vérifier pour le reste (OWNERCHECKS, 2026-12-23)

Desk check of public documents only: no login, no account, no ids, no orders. Every quote below (25 words or fewer) was
checked verbatim against the page as fetched on 2026-12-23 by [`scripts/owner_checks_fetch.py`](../../scripts/owner_checks_fetch.py)
(`check`: 119 quotes, 0 missing). URL, UTC fetch time, HTTP status and sha256 of each of the 57 pages are in
[`owner_checks_20261223/sources.json`](owner_checks_20261223/sources.json); the per-check record is
[`research/allocator/owner_checks_evidence.json`](../../research/allocator/owner_checks_evidence.json). The booleans in
`research/allocator/owner_checks.example.json` are unchanged: only the owner sets them. This is not legal or tax advice.

## Résumé pour le propriétaire

- **Ton argent réel reste à 100 % en cash** tant que deux contrôles ne sont pas faits : ton accès aux dérivés Kraken
  (EEE) et le montant que tu acceptes de perdre à moitié d'un coup. Ce sont les deux seuls que l'allocateur exige
  pour le carry Kraken + Hyperliquid (CARRY_KHL a déjà passé `go_real`). Ensemble, ils débloquent le placement
  papier d'aujourd'hui : **+36 €/an à 2 000 €, +201 € à 10 000 €, +502 € à 25 000 €, +956 € à 50 000 €** au-dessus du
  Livret A/LDDS (`research/allocator/2026-12-23.md`, cas a). Les deux contrôles de rendement (lignes 4 et 5) ajoutent
  +5 €/an à 2 000 €, +25 € à 10 000 € et +391 € à 50 000 € (cas b moins cas a). Les autres ne débloquent rien
  aujourd'hui.
- **Déjà répondu par les pages publiques, rien à vérifier :**
  - **Passe tes ordres dans Kraken Pro, jamais dans l'appli Kraken simple.** L'appli facture 0,25 % à l'entrée et
    0,25 % à la sortie ; Kraken Pro facture 0,02 % (maker) et 0,05 % (taker). L'écart, 0,20 point (20 pb) à chaque
    ordre, dépasse à lui seul tout le coût mesuré d'un ordre Kraken du carry (18 pb par jambe et par sens, R510).
  - La promotion « 0 frais » sur les perps EEE a fini le 19 juillet 2026 et ne valait que pour un nouveau compte.
    Les « Futures Rewards » ne sont pas offerts dans l'EEE.
  - Changer des euros en USDC coûte 0,20 % dans Kraken Pro au premier palier. Tu n'en as besoin que pour le coussin
    USDC : l'euro sert lui-même de marge (décote 0 %, conversion 0 %).
  - Plafonds : Livret A 22 950 €, LDDS 12 000 €, LEP 10 000 € si ton revenu fiscal de référence 2026 ne dépasse pas
    23 028 € pour une part. **Si tu as droit au LEP, tes 10 000 premiers euros rapportent 2,5 % net sans risque**
    (50 €/an sur 2 000 €) au lieu de 1,7 % au Livret A. C'est le premier placement à remplir, et il réduit l'avance du
    carry, que l'allocateur calcule aujourd'hui contre le Livret A.
- **Deux points que le labo croyait réglés et qui ne le sont pas :**
  - **Le levier 10x.** D'après sa politique d'exécution (document daté 2025), Kraken envoie les ordres de perps des
    clients EEE sur un marché situé au Royaume-Uni (le MTF de Crypto Facilities Ltd, surveillé par la FCA). La règle de l'AMF n'autorise 10x que sur une plateforme de l'UE, ou
    d'un pays tiers lié à l'AMF par un accord de coopération ; sinon c'est 2x. Aucune page lue ne dit si ce MTF
    compte. Laisse ce contrôle à « non » : l'allocateur reste à 2x de toute façon, donc tu ne perds rien.
  - **L'Auto Earn sur l'USDC qui sert de marge.** Les pages Kraken se contredisent : l'une dit que l'USDC en Auto Earn
    reste disponible pour trader, une autre que l'USDC placé en Opt-In est retiré du solde de trading. Seul ton
    relevé peut trancher. L'enjeu : environ +25 €/an à 10 000 €.
- **Impôts.** Le site impots.gouv (mis à jour le 17/07/2026) confirme le **PFU de 31,4 %** (12,8 % d'impôt + 18,6 % de
  prélèvements sociaux) sur les plus-values de cryptos d'un particulier. Pour les perps, aucun texte lu ne tranche
  entre le régime des cryptos (art. 150 VH bis) et celui des instruments financiers à terme (art. 150 ter). La
  différence porte sur les pertes : reportables 10 ans sous 150 ter, perdues en fin d'année sous 150 VH bis. Le labo
  compte déjà le pire cas (31,4 % sur chaque gain, aucune perte récupérée). Écris à ton service des impôts avant ta
  déclaration de 2027, et déclare ton compte Kraken sur le formulaire 3916-bis.
- **Dans quel ordre :** section 2. Les trois premières vérifications prennent moins d'une heure et ne coûtent rien.

## 1. Tableau des contrôles

Confiance : **répondu** (une page publique le dit), **probable** (les pages y mènent, seul ton compte le montre),
**inconnu** (pages contradictoires ou muettes). Dates entre parenthèses : « Last updated » de la page.

| # | Contrôle | Ce que disent les sources publiques (citation, lien) | Confiance | Où le confirmer dans ton compte |
|---|---|---|---|---|
| 1 | `kraken_eea_derivatives_access` : accès aux perps Kraken depuis la France | Dérivés EEE vendus par PEDSL-CY, entreprise MiFID agréée par la CySEC (licence 342/17) ; la France figure dans la liste EEE et aucune restriction EEE ne vise les dérivés. « An account must fulfill both the verification and geographic requirements to unlock Kraken Derivatives. » ([éligibilité EEE](https://support.kraken.com/articles/derivatives-eligibility-requirements-eea), 11/12) ; « If you select any MiFID II licensed products, you will be prompted to complete the appropriateness questionnaire and provide your TIN. » ([activation](https://support.kraken.com/articles/unlock-derivatives-eea)) | probable | Kraken Pro : compte « Fully verified » ; en choisissant le produit Dérivés, remplir le questionnaire d'adéquation et ton numéro fiscal (sur ton avis d'impôt). C'est fait quand le ticket d'ordre d'un perp (BTC) s'ouvre sans blocage. Ne passe aucun ordre. |
| 2 | `leverage_cap_10x_pcca` : plafond 10x | Kraken : « The initial margin required to open a position starts from 10%, which represents a maximum leverage level of 10x. » ([marges EEE](https://support.kraken.com/articles/portfolio-management-eea), 18/12). AMF : « 10% of the notional value of the PCCA for those traded on a PCCA trading platform, or 50% of the notional value for other PCCA » ([décision AMF](https://www.amf-france.org/sites/institutionnel/files/private/2026-12/AMF%E2%80%99s%20decision%20of%201%20August%202019,%20amended%20on%2019%20November%202026.pdf)). Lieu d'exécution : « operated by Crypto Facilities Ltd in the UK and supervised by the Financial Conduct Authority » ([politique d'exécution PEDSL](https://assets-cms.kraken.com/files/51n36hrp/facade/c86e7deafbed5d4b179ea73d093fab83a35714b6.pdf)) | inconnu | Ticket d'ordre d'un perp dans Kraken Pro : le maximum du sélecteur de levier affiché pour ton compte (10x ou 2x). Inutile pour l'allocateur, qui reste à 2x. |
| 3 | `money_losable_half_at_once` : argent dont tu acceptes de perdre la moitié d'un coup | Aucune source publique ne peut répondre. Repères du labo : perte « 1 année sur 20 » d'environ 3 % de la mise, mais une liquidation du short Hyperliquid à 2x coûte 21,6 % du capital du carry (ALLOCATOR2), et Kraken peut solder un contrat sans préavis (carte A1, ligne 12). | inconnu (toi seul) | Aucun écran. Écris le montant en euros dont tu pourrais perdre la moitié en un jour sans changer tes projets ; la mise réelle ne le dépasse pas. |
| 4 | `kraken_auto_earn_accrues_while_posted` : l'Auto Earn USDC continue-t-il pendant qu'il sert de marge ? | Pour : « Assets enabled in Auto Earn are still available to trade (including spot and margin trades on Kraken Pro) or withdraw at any time. » ([Auto Earn](https://support.kraken.com/hc/en-us/articles/overview-of-rewards-on-kraken), 10/11). Contre : « while opted In, will be removed from your trading and equity balances. » ([Opt-In](https://support.kraken.com/articles/360044886311-overview-of-opt-in-rewards-on-kraken), 16/12) ; « Stablecoins are utilised by PTL as soon as they are contributed. » ([blog EEE](https://blog.kraken.com/product/fixed-rate-rewards/oir-is-live-in-europe), 17/12) | inconnu | Kraken Pro, Unified Wallet activé (interrupteur dans les réglages du compte), Auto Earn activé sur l'USDC, une petite position perp ouverte : (1) la marge disponible compte l'USDC (décote 0,50 %) ; (2) History > ledger montre la récompense USDC de la semaine pendant que la position reste ouverte. |
| 5 | `hl_pm_idle_usdc_earns_as_margin` : l'USDC du compte Hyperliquid rapporte-t-il en portfolio margin ? | « Under PM, any idle USDC balance is automatically supplied to earn yield. » ; « Account must have no open positions, open orders, or active TWAP orders before enabling » ([FAQ HL](https://hyperliquid.gitbook.io/hyperliquid-docs/support/faq/portfolio-margin.md)) ; condition « account value >$10k » ([docs](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/portfolio-margin)). Les docs ne disent pas si l'USDC qui couvre les shorts est « idle ». | inconnu | app.hyperliquid.xyz, page Portfolio : activer le portfolio margin avant d'ouvrir les shorts ; puis l'onglet des intérêts (mis à jour chaque heure) crédite-t-il des intérêts pendant que les shorts sont ouverts ? Seulement au-delà de 10 000 $ sur HL (mise d'environ 19 000 € ou plus). |
| 6 | `lighter_llp_deposit_access` : dépôt dans le LLP de Lighter | Conditions du 21/12/2026, pays exclus : « located in, a resident of, or organized in the United States, Canada, the UK, China, North Korea, Russia, Ukraine, Cuba, Iran, Venezuela, Syria, Turkey » ([Lighter](https://lighter.xyz/terms)). « For every 1 LIT staked, participants may deposit up to 10 USDC into the LLP. » ([LIT](https://docs.lighter.xyz/about-lighter/lit-utility)) | probable | app.lighter.xyz avec ton portefeuille : la page Staking affiche la limite de dépôt LLP (10 USDC par LIT stakés) et le bouton de dépôt est actif. Ne dépose rien. |
| 7 | `hlp_deposit_access` : dépôt dans le coffre HLP | « The community can provide liquidity for the vault and share its pnl. » ; « The deposit lock-up period is 4 days. » ([HLP](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults)). Les conditions d'utilisation ne s'affichent pas sans navigateur ; lues le 14/12 par le labo (carte A1, ligne 14) : la France n'y est pas exclue. | probable | app.hyperliquid.xyz > Vaults > HLP : le bouton Deposit est actif pour ton portefeuille. Ne dépose rien. |
| 8 | `orderly_extended_access_france` : Orderly (via WOOFi Pro) et Extended | Liste de blocage d'Orderly (API lue aujourd'hui) et pays exclus de WOOFi Pro (12/11/2026) : pas la France. Extended (30/10/2026) ne nomme pas la France mais exclut aussi « any other individual or entity whose access to or use of the Extended Protocol, website, API, and services would be contrary to any applicable law » ([Extended](https://docs.extended.exchange/legal/terms-of-use/interface-terms-of-use)) | probable | Connecte ton portefeuille sur WOOFi Pro et sur Extended : aucun message de restriction, l'écran de dépôt s'ouvre. Ne dépose rien. |
| 9 | Place restante sur Livret A / LDDS, droit au LEP (EURBASE) | « Le montant maximum d'épargne inscrit sur le livret A est de 22 950 € » ([F2365](https://www.service-public.gouv.fr/particuliers/vosdroits/F2365)) ; « Le plafond du LDDS est de 12 000 € » ([F2368](https://www.service-public.gouv.fr/particuliers/vosdroits/F2368)) ; LEP 10 000 €, revenu fiscal de référence 2026 au plus 23 028 € pour une part ([F2367](https://www.service-public.gouv.fr/particuliers/vosdroits/F2367)) | répondu (règles) | L'appli de ta banque : soldes du Livret A et du LDDS. Ton avis d'impôt 2026 (ou 2025) : « revenu fiscal de référence » et nombre de parts. |
| 10 | Barème des frais perps : Kraken Pro ou appli (DEEPBID) | L'API liste deux barèmes « Consumer » à 0,25 %/0,25 % ([API](https://futures.kraken.com/derivatives/api/v3/feeschedules)). Page « App only » EEE : « Entry: 0.25% fee applied to $1,000 = $2.50 » ([appli](https://support.kraken.com/articles/futures-on-the-kraken-app-eea), 18/12). Kraken Pro, palier 1 : « Futures 0.02% 0.05% » ([frais Pro](https://www.kraken.com/pro/fees)) | répondu | Trader dans Kraken Pro seulement. Après un premier petit ordre : History > « Derivatives ledger » montre 0,05 % du notionnel pour un ordre taker (0,25 % voudrait dire le barème de l'appli). |
| 11 | Promotion 0 frais EEE et Futures Rewards | « ends on July 19, 2026 » ; « have no prior or existing Kraken account at the time of registration » ([promotion](https://www.kraken.com/legal/eea-futures-fee-waiver-promotion-terms)) ; « Futures Rewards are not available for clients located in the United States, United Kingdom, Australia, Canada, and the EEA. » ([rewards](https://support.kraken.com/articles/futures-rewards-on-kraken)) | répondu | Rien à vérifier. Les Futures Rewards (promotions) n'ont rien à voir avec l'Earn sur le collatéral (ligne 4). |
| 12 | USDC sur Arbitrum One pour un compte Kraken français (REBALANCE) | « USDC (Arbitrum One (USDC)) * 1 USDC 4 USDC » (frais, minimum) et « Some currencies listed below are not available in specific countries » ([retraits](https://support.kraken.com/articles/360000767986-cryptocurrency-withdrawal-fees-and-minimums)). La liste EEE des actifs interdits (01/12) nomme l'USDT, l'USDe, l'USDS, pas l'USDC ([licences](https://support.kraken.com/articles/where-is-kraken-licensed-or-regulated)). | probable | Kraken > Déposer > USDC : la liste des réseaux montre « Arbitrum One (USDC) » avec une adresse ; Retirer > USDC : Arbitrum One, frais 1 USDC, minimum 4. |
| 13 | Retrait Hyperliquid directement vers l'adresse de dépôt Kraken (REBALANCE) | « There is a $1 fee for withdrawing at the time of this writing and withdrawals take approximately 5 minutes to finalize. » ; la destination est une adresse quelconque ([API HL](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint)). Sens inverse : dépôt USDC Arbitrum « from a centralized exchange or another defi wallet » ([HL](https://hyperliquid.gitbook.io/hyperliquid-docs/onboarding/how-to-start-trading)). Rien ne dit que Kraken crédite un envoi du pont Hyperliquid. | probable | Retire 10 USDC de Hyperliquid vers ton adresse USDC Arbitrum One de Kraken ; regarde Kraken > History > dépôts environ 25 minutes plus tard. Puis renvoie au moins 4 USDC de Kraken vers l'adresse de dépôt Hyperliquid. Coût : environ 2 $. |
| 14 | Frais pour changer des EUR en USDC chez Kraken (REBALANCE) | « Symmetric maker and taker fees for FX, stablecoin-base and pegged-token pairs on Kraken Pro, by 30-day spot crypto trading volume tier. » ; palier 1 : « 1 $0+ 0.20% 0.20% USDT/USD » ([frais Pro](https://www.kraken.com/pro/fees)). L'euro est lui-même collatéral : « Euro EUR 0% 0.0% » ([collatéral EEE](https://support.kraken.com/articles/collateral-currencies-eea)) | répondu (Kraken Pro) | Kraken Pro, marché USDC/EUR : les frais estimés sur le ticket avant de confirmer (0,20 % attendu). Le prix de conversion de l'appli simple n'a pas été trouvé. |
| 15 | Intérêt sur les pertes non couvertes en USD (EURBASE) | Page des frais : « Non-USD backed losses will incur a charge at a rate starting at 0.0025% per hour » ; « Charges can be avoided by ensuring the account is sufficiently collateralized with USD, USDC, USDG, and/or USDT » ([frais dérivés](https://support.kraken.com/hc/en-us/articles/4844392809620-Fees-for-Multi-Collateral-Futures)) ; la page des frais EEE renvoie à celle-ci. La FAQ Unified Wallet dit « Typical Rate: 0.01% per hour (~87.6% APR if sustained) », dans une FAQ générique dont les décotes « typiques » ne sont pas celles de l'EEE. | probable (0,0025 %/h) | History > « Derivatives ledger » : des lignes d'intérêt horaires quand une perte Kraken n'est pas couverte en USD. Avec le coussin USDC, il n'y a pas de frais : la question disparaît. |
| 16 | Régime fiscal des perps (EURBASE) | 150 VH bis : « cession à titre onéreux d'actifs numériques ou de droits relatifs à ces biens » ; 150 ter : « l'ensemble des instruments financiers à terme », dont « des contrats financiers avec paiement d'un différentiel » ([BOFiP](https://bofip.impots.gouv.fr/bofip/9589-PGP.html)) ; taux : « PFU de 31,4 % (12,8 % d'impôt + 18,6 % de prélèvements sociaux) » ([impots.gouv](https://www.impots.gouv.fr/particulier/questions/comment-declarer-les-plus-ou-moins-values-sur-cessions-dactifs-numeriques)). Détails en section 4. | inconnu | Pas un écran de compte : une question écrite à ton service des impôts avant la déclaration de 2027 ; à la déclaration, formulaire 2086 ou 2074, et 3916-bis pour le compte Kraken. |

## 2. Dans quel ordre faire les vérifications

Les moins chères qui débloquent le plus d'argent d'abord. Montants : allocateur v2 du 2026-12-23, papier, au-dessus
de l'échelle Livret A/LDDS, après impôt.

1. **Livret A, LDDS, LEP** (ligne 9) : 2 minutes, 0 €. Fixe le seuil de chaque euro. Si tu as droit au LEP, ses
   10 000 € à 2,5 % passent avant tout le reste.
2. **Ton montant « perdable à moitié »** (ligne 3) : une décision, 0 €. Sans lui, aucun euro réel ne va au carry.
3. **Accès aux dérivés Kraken** (ligne 1) : vérification, questionnaire, numéro fiscal, environ 30 minutes, 0 €. Avec
   le n° 2, il débloque tout le carry : +36 €/an à 2 000 €, +201 € à 10 000 €, +502 € à 25 000 €, +956 € à 50 000 €.
4. **Kraken Pro, pas l'appli** (lignes 10-11) : rien à vérifier avant ; au premier ordre, lire le frais dans le
   « Derivatives ledger ».
5. **Écrans USDC Arbitrum One de Kraken** (ligne 12), 2 minutes, 0 € ; puis **l'aller-retour de 10 USDC** entre
   Hyperliquid et Kraken (ligne 13), environ 2 $. Il faut ces deux-là pour la règle de bande de REBALANCE (2,6 à 8,9
   virements par an).
6. **Frais EUR → USDC** (ligne 14) : regarder le ticket, 0 €. Seulement pour le coussin USDC.
7. **Intérêt sur pertes non couvertes** (ligne 15) : rien à faire si tu gardes le coussin USDC ; relire le ledger après
   quelques semaines.
8. **Auto Earn pendant qu'il sert de marge** (ligne 4) : demande une petite position ouverte ; environ +25 €/an à
   10 000 € (cas b moins cas a, où seul ce rendement joue).
9. **Portfolio margin Hyperliquid** (ligne 5) : seulement au-delà de 10 000 $ sur Hyperliquid (mise d'environ
   19 000 € ou plus) ; à 50 000 €, les lignes 4 et 5 ensemble valent +391 €/an, surtout par Hyperliquid.
10. **Levier 10x** (ligne 2) : ne rapporte rien (l'allocateur reste à 2x). À laisser à « non ».
11. **HLP, LLP, Orderly/Extended** (lignes 6-8) : ne rapportent rien aujourd'hui (après impôt, 0,53 ; 0,56 et 0,14
    pb/jour, sous le seuil de 0,68). À faire seulement si R446/R447 (8 février 2027) ou R620 (23 mars 2027) passent.
12. **Impôts** (ligne 16) : en parallèle, avant la déclaration de 2027. Le labo compte déjà le pire cas.

## 3. Method and notes per check (technical body)

**How the pages were read.** `scripts/owner_checks_fetch.py fetch` downloads each URL with curl (at most 2 requests a
second per host), stores the body in a temporary cache outside the repo, and records URL, final URL, UTC time, HTTP
status, content type, size and sha256. Text comes from a standard-library HTML parser (scripts and styles dropped),
JSON dumps, or pypdf for PDFs. `check` asserts each quote is present verbatim after whitespace, typographic quotes and
two extraction artefacts are normalised (a space before punctuation, a space after a French elided article). All 57
pages answered HTTP 200; Hyperliquid's terms page is a JavaScript app and gave no text.

**Corrections to what the lab or the orchestrator's search said.**
- *"K-Perps up to 10x on a MiFID-regulated platform (PEDSL-CY, CySEC 342/17)."* Half right. PEDSL-CY is the MiFID
  broker (CySEC 342/17, confirmed on Kraken's licences page). The trading venue is the UK MTF of Crypto Facilities Ltd
  under the FCA (PEDSL-CY order execution policy). Under the AMF decision a third-country platform qualifies for 10x
  only with an investor-protection framework and an AMF cooperation agreement under art. L.632-7 CoMoFi. No page
  read shows that agreement, so `leverage_cap_10x_pcca` stays **unknown**. The policy PDF carries "© 2025" and no
  version date, so a newer venue choice cannot be ruled out; Kraken's instruments API marking 189 of 195 perps
  `mtf: true` (`docs/reviews/venue_access_fr_20261110.md`, addendum) fits it. It does not matter at today's numbers:
  `scripts/allocate.py:236` and `:589` raise the cap from 2x to 10x and the allocation still picks 2x.
- *"Auto Earn funds remain in the Main wallet and stay tradable."* Confirmed (wallets page 2026-11-16; Auto Earn page
  2026-11-10, which names spot and margin trades, not futures). The Opt-In page (2026-12-16) says opted-in BTC, USDG,
  USDC and USDT "will be removed from your trading and equity balances", and the EEA launch post says stablecoins pass
  to PTL "as soon as they are contributed". Kraken's licences page (2026-12-01) still says EEA Opt-In is Bitcoin-only,
  which the 2026-12-17 post supersedes ("Until now, Opt-In Rewards in Europe was a Bitcoin-only club"). EEAYIELD's
  PARTLY becomes **unknown**: the pages now conflict on whether Auto Earn USDC counts as margin at all.
- *"The EEA fee waiver ended 2026-07-19, new accounts only."* Confirmed: "ends on July 19, 2026", and the participant
  must "have no prior or existing Kraken account at the time of registration".
- *"Futures Rewards are promotions not offered in the EEA."* Confirmed (page 2026-12-11). They are loss-protection and
  fee-credit promotions; they say nothing about Earn on collateral.
- **DEEPBID's open question is answered.** The two "Consumer" schedules at 0.25%/0.25% match Kraken's app-only EEA page
  ("Entry: 0.25% fee applied to $1,000"), so a French retail client pays 0.25% a side in the plain Kraken app and
  0.02%/0.05% in Kraken Pro (tier 1, EEA fee page and Pro fee page). Mapping the API names to the app is my inference;
  the 0.25% app fee is on the page.
- **EURBASE's two uncovered-loss rates.** The 0.0025%/h schedule (tiers to 0.0125%, effective 2026-02-26) is on the
  derivatives fees article that Kraken's EEA fee page links to for "Fees for Multi-Collateral Derivatives". The
  0.01%/h "Typical Rate" sits in the Unified Wallet FAQ beside "typical" haircuts ("USDC: 1-2% haircut") that differ
  from the EEA collateral table (USDC 0.50%), so I read the FAQ as illustrative: **likely 0.0025%/h** below
  100,000 USD. A USDC buffer avoids the charge either way.
- **REBALANCE's Kraken deposit fee.** The deposit-fee article it cited (360001388206) now redirects to "new asset
  listing requests"; no current page states USDC deposit fees. The 10-USDC test (row 13) shows it.

## 4. Tax: what the BOFiP and impots.gouv say about perps and funding (sources only, no advice)

| | Art. 150 VH bis (digital assets) | Art. 150 ter (forward financial instruments) | BNC |
|---|---|---|---|
| Scope | "cession à titre onéreux d'actifs numériques ou de droits relatifs à ces biens"; digital assets exclude tokens with "caractéristiques des instruments financiers" (L. 211-1) (BOI-RPPM-PVBMC-30-10) | "l'ensemble des instruments financiers à terme" of the CoMoFi, including "des contrats financiers avec paiement d'un différentiel" (BOI-RPPM-PVBMI-70-10) | IFT profits "réalisées à titre habituel" go to BOI-BNC-SECT-50-20; digital assets traded "dans des conditions analogues à celles qui caractérisent une activité professionnelle" (art. 92, ACTU-2023-00099) |
| Funding | not addressed | profit per contract = "la différence entre les sommes reçues et les sommes versées", so funding paid and received counts (my reading; funding is not named) | as business income |
| Rate | PFU 31.4%: "12,8 % d'impôt + 18,6 % de prélèvements sociaux" (impots.gouv, 2026-07-17); option for the scale (box 3CN) | "un taux forfaitaire en application du 1 de l'article 200 A" (BOFiP), scale on option; 18.6% social levies on these profits: **secondary only** (LFSS 2026 summaries); 50% if the account keeper is in a non-cooperative state | progressive scale (not read on a fetched page) |
| Losses | same year, same kind; "ne se reporte pas sur les années suivantes" (impots.gouv) | same kind, "même année ou des dix années suivantes"; never against global income (BOFiP) | not read |
| Forms | 2086 (boxes 3AN/3BN); exempt if total disposals ≤ 305 € a year | 2074 (CERFA 11905), result carried to the 2042 | not read |
| Foreign accounts | 3916-3916-bis for each digital-asset account abroad (art. 1649 bis C): Kraken (Ireland, Cyprus) | same | same |

- **What decides between them, from these texts.** (1) Is a crypto perpetual a "contrat financier" (L. 211-1 III and
  D. 211-1 A CoMoFi) or a "droit relatif" to digital assets? ESMA (24 Feb 2026, read by the lab on 2026-11-10) calls
  perps likely CFDs; the AMF decision
  of 19 Nov 2026 regulates them as a CFD-type product sold by an investment firm; that points to 150 ter. This is the
  lab's reading (`docs/archive/answers_20261124.md`), not a ruling, and no tax text read names perpetuals.
  (2) Occasional versus habitual: impots.gouv puts "opérations nombreuses et sophistiquées sur cryptomonnaies tout au long
  de l'année" in BNC, while the BOFiP calls that regime one for "cas d'espèce exceptionnels". A hand-run book with
  daily checks and a few transfers a year is in between.
- **Numbers that move.** The lab taxes each book's yearly gain at 31.4% with no loss refund, which is the 150 VH bis
  worst case. Under 150 ter a losing year's loss offsets the next ten years' gains: on the allocator's 1-in-20 loss
  (about 3% of the stake) that is up to 0.94% of the stake recovered later (3% × 31.4%), if later gains exist.
- **The 31.4% rate** is primary for 150 VH bis (impots.gouv). For 150 ter, the 12.8% part follows from art. 200 A
  (CGI text not fetched: Légifrance answered with a human check on 2026-12-14); whether the 1.4-point CSG rise of the
  LFSS 2026 covers IFT profits is from secondary sites only (sjf-avocats, ANSA, others in the search of 2026-12-23).

## 5. What was not checked
- No account was opened or logged into; the account steps quote Kraken's own help pages where they name a screen
  ("History", "Derivatives ledger", the account-settings switch for Unified Wallet), otherwise they describe it.
- Hyperliquid's terms (JavaScript); the AMF-FCA cooperation agreement under L.632-7; the CGI on Légifrance; the LFSS 2026
  text; BOI-BNC-SECT-50-20 (criteria of habitual trading); form 2042-C-PRO for BNC; whether self-custody wallets
  (Hyperliquid, Lighter) need a 3916-bis line; Kraken's per-country network list; the plain-app EUR to USDC price.
- Lawfulness for a French resident of DEX perps (Hyperliquid, Lighter, Orderly front ends, Extended): no regulator
  page names them; one law firm's opinion is in `docs/reviews/venue_access_fr_20261110.md`.

Reproduce: `python scripts/owner_checks_fetch.py fetch` (about 2 minutes, 57 pages), then
`python scripts/owner_checks_fetch.py check`. Pages change: a new fetch can fail a quote, which is the point.
