# Back to basics: where a return comes from, who we are in the market, and how long an edge lives (2026-12-24)

Written by Kiro's orchestrator, at the owner's request of 2026-12-24 (French, paraphrased): "Shouldn't you read more and
inform yourself while your agents work? Be more creative, question the things you take as very arbitraged or
rudimentary. Shouldn't we go back to the basics?" He also asked how to know until when a fixed strategy will keep
working. No test is run here. It is a reading note, a self-assessment, and the rule the next tests must follow.

## Résumé pour le propriétaire

**Mon avis, en trois phrases.**
1. Tu as raison sur le fond. Je passais surtout mon temps à lancer et fusionner des tests voisins, et pas assez à
   repartir des causes. Le carry Kraken + Hyperliquid, seul gain mesuré, avait été trouvé avant ma campagne. Mes vagues
   l'ont surtout vérifié et rendu utilisable (taille, risque, allocation), et presque toutes les idées voisines ont
   échoué.
2. « Statique ou dynamique » n'est pas la bonne question. La bonne question est « cause ou motif ».
   - Une règle fixe qui repose sur une cause, quelqu'un qui paie pour une raison, dure tant que la cause dure.
   - Une règle qui repose sur un motif vu dans les prix s'use dès qu'elle est connue.
   - Le « dynamique » utile consiste à surveiller la cause et à sortir quand elle meurt. Réapprendre les prix chaque
     heure n'a jamais battu une règle fixe au labo, frais compris.
3. « Jusqu'à quand ? » ne se devine pas sur un historique. On le sait en surveillant trois choses : la cause, la vitesse
   d'usure habituelle de ce type d'avantage, et une alarme statistique sur les résultats réels.

**Les cinq seules raisons durables de gagner.** Pour que je gagne en moyenne, quelqu'un en face doit accepter de perdre
en moyenne. Il n'y a que cinq raisons :
1. il paie pour se débarrasser d'un risque, comme une assurance ;
2. il paie pour être servi tout de suite, parce qu'il est pressé ou forcé de vendre ;
3. il est bloqué par une règle et ne peut pas aller ailleurs ;
4. il cherche autre chose que l'argent : le frisson d'un pari, la fidélité à une plateforme ;
5. il en sait moins, ou il est plus lent.

La cinquième appartient aux grandes firmes. Notre carry vient surtout de la troisième et de la première. Des petits
traders paient pour avoir du levier avec peu de mise, et les gros arbitragistes ne viennent pas sur les petites cryptos
de Kraken.

**Nos vrais atouts.** On est petits, patients et sans contraintes.
- **Petits.** Un avantage qui ne peut accueillir que 100 000 € n'intéresse aucun fonds : il reste pour nous. C'est
  exactement le cas du carry : 97 % de son gain vient de cryptos échangées pour moins de 100 000 $ par jour.
- **Patients.** Personne ne peut nous retirer notre argent quand une position va mal, donc on peut attendre.
- **Accès aux plateformes européennes régulées.**

Nos handicaps : les frais, la vitesse, l'information, et le petit nombre de paris.

**La règle de recherche qui en découle.** Chercher des avantages trop petits ou trop pénibles pour les professionnels,
qui paient la patience ou un risque borné, sur des plateformes accessibles depuis la France, et tenus des jours ou des
mois.

**Les questions de base que je me suis posées aujourd'hui.**

| Ce qu'on croyait | Ce que disent les faits | Ce qu'on en fait |
|---|---|---|
| « Le carry vient de l'isolement de Kraken » | Selon la recherche de la BRI, le carry crypto vient surtout de petits traders qui veulent du levier avec peu de mise, face à trop peu de capital d'arbitrage. Un carry élevé précède souvent des krachs | Le carry est aussi une prime contre les krachs : il faut s'attendre à de rares grosses pertes. Et il faut chercher où naît la demande de levier |
| « Attendre ne paie plus » (stETH : 0,12 pb par jour) | Vrai là où les acheteurs naturels abondent. Dans les petites poches d'ETH « restaké » (rsETH, ezETH), la décote était d'environ 50 pb fin septembre 2026 | C'est petit et ça demande d'attendre : notre terrain. À tester dès qu'un marché de sortie lisible existe |
| « Vendre de l'assurance sur options paie toujours » | En crypto, la prime fond : +8 points de volatilité sur 2021-2026 pour le BTC, +0,7 en 2026 | Les institutions l'ont prise. Ce n'est plus notre terrain |
| « Plus rapide, c'est mieux » | Tout ce qu'on a testé à moins d'un jour a perdu, à cause des frais ou des plus rapides | Plus de stratégie de moins d'un jour. On n'améliore que les entrées des stratégies lentes |
| « Il suffit de battre le Livret A » | C'est la barre sans risque. Une stratégie risquée devrait aussi battre un placement risqué simple, au long historique | Ajouter cette comparaison de base aux rapports, à titre d'information |
| « Plus de tests, plus de chances » | Sur des millions d'essais, un résultat à t = 2 ne veut presque rien dire. 15 % de nos expériences jugées réussissent | Moins de tests, mieux fondés |

**Ce que je change.**
- Avant tout nouveau test, je remplis une fiche de cinq questions :
  1. qui paie, et pourquoi ;
  2. pourquoi les gros ne le prennent pas ;
  3. ce qui le tuerait, et comment on le verrait venir ;
  4. combien on peut y mettre ;
  5. le pire cas.

  Seules les bonnes fiches sont testées.
- Pendant que les agents travaillent, je lis les sources de base (liste en bas) au lieu de seulement orchestrer.
- Le carry reçoit une règle de sortie liée à sa cause, pas seulement à ses résultats.

**Pour l'argent réel : rien ne passe la barre aujourd'hui.** La barre : réussir un test figé sur des données que
personne n'avait vues, avec une cause encore vivante. Le carry est le plus proche. Ses premiers vrais verdicts
arrivent vers le 17 février 2027 (R509), puis à partir du 30 juin 2027.

## 1. Where a durable return comes from
A trade earns on average only if the other side accepts, on average, to lose to it. A reason must make that loss
worth it to the payer, or unavoidable. The literature knows five reasons. Ilmanen (2011, *Expected Returns*) and
Pedersen (2015, *Efficiently Inefficient*) organise the field along these lines; neither book is re-read here.

| Source | Who pays, and why they keep paying | Why it can last | The lab's evidence |
|---|---|---|---|
| 1. Risk transfer (insurance, risk premia) | Holders who want a risk gone, or leverage seekers who pay to hold it | The risk is real, and someone must bear it | CARRY_KHL in part. The crypto variance premium is shrinking: R411, DVOL minus next-30-day realized volatility, BTC +8.15 vol points over 2021-2026, 2026 +0.7 |
| 2. Immediacy (liquidity provision) | Forced or impatient sellers: liquidations, redemptions, unlocks, index changes | The need recurs. The fast form belongs to market makers; the slow form needs balance sheet and patience | Fast form lost (R865, R700-R702). Slow form: the stETH wait is priced at 0.12 bp/day (R885); thin LRT pools were about 50 bp under redemption in the last week of September 2026 (R885's label R887) and are untested (M1220, K37) |
| 3. Constraints (segmentation, limits to arbitrage) | Clients who cannot go elsewhere: regulation, mandates, leverage caps | Lasts while the constraint holds and big capital stays out | CARRY_KHL (Kraken's EEA clientele, R895, R894, R865). One Trading and Bitstamp had the same form, and their gaps closed in Q4 2026 (R878, R566) |
| 4. Preferences other than money | Lottery seekers, loyal users, gamblers | Preferences are stable, but the side that profits is crowded | Home tokens weak (R866). Points farming paid only through one outlier (R921) |
| 5. Information and speed | The slower or less informed | Only for those who are faster or better informed | Every sub-daily test lost (R431, R701, R702, R865, DYN1 hourly) |

Schmeling, Schrimpf and Todorov ([BIS WP 1087](https://www.bis.org/publications/working-paper-1087-crypto-carry);
*Management Science*, [doi 10.1287/mnsc.2024.05069](https://doi.org/10.1287/mnsc.2024.05069)) find the following:
- crypto carry can exceed 40% a year;
- conventional rate differentials explain little of it;
- it is driven by smaller traders who want leveraged exposure with little upfront capital, against limited arbitrage
  capital;
- the interplay with margins and liquidations helps explain why crashes are frequent (paraphrased).

For CARRY_KHL, two consequences follow:
- It is a premium for the risk that the levered side crashes, as much as a segmentation gap. Rare large losses are
  part of its nature. That is consistent with the allocator's tail, a Hyperliquid failure, and with REBALANCE's
  liquidation work.
- It should appear wherever retail leverage demand meets scarce arbitrage capital. Gaps are born there, and they die
  when capital arrives (Q4 2026 for One Trading and Bitstamp).

## 2. Who we are: the comparative advantage of a small, patient, EU-regulated investor
- **Small.** Berk and Green ([2004](https://www.journals.uchicago.edu/doi/10.1086/424739); NBER
  [w9275](https://www.nber.org/system/files/working_papers/w9275/w9275.pdf)) explain why skilled active managers do not
  outperform: capital flows to them, and decreasing returns to scale in active management compete their edge away. An
  edge with a capacity of a few hundred thousand euros is beneath a fund's operating cost. It stays available to a
  2k-50k EUR account. This is what the lab found without naming it: 97% of R508's return comes from coins trading
  under $100k a day, and the carry's liquid half pays below cash (R920).
- **Patient.** In Shleifer and Vishny (1997, "The Limits of Arbitrage", *J. Finance* 52(1), not re-read here),
  professional arbitrageurs manage other people's money and lose it when a mispricing widens, so they cannot always
  hold. A self-funded account with no redemptions can hold through a widening, or wait out a lockup or redemption
  queue.
- **Access.** EEA-regulated venues: Kraken, Bitstamp, One Trading.
- **Disadvantages, measured:**
  - The cost per trade is about 20 times a large market maker's: Flow Traders about 0.24 bp per euro traded, a retail
    taker about 5 bp (`docs/methods/adaptive_policy.md`). On Hyperliquid, the maker fee is 0 only above $500M of
    14-day volume ([fee schedule](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees)).
  - Speed: stale quotes are picked off (R865: 49% of k = 10 bp fills).
  - Few independent bets. The learnability factor L in `adaptive_policy.md` grows with the number of results a day.
  - A personal tail limit.

**The search rule that follows.** Look for edges of sources 1-3 with these traits:
- their capacity is below what professionals bother with, or they are too inconvenient for them;
- they pay for patience or for a bounded risk;
- they trade on venues reachable from France;
- they are held for days to months.

Source 5 is closed to us, and source 4 is crowded on the profitable side.

## 3. How long an edge lives, and how to know
- **Patterns die when they are known.** McLean and Pontiff
  ([2016, *J. Finance*](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2156623)) studied 97 published predictors:
  - portfolio returns were 26% lower out of sample, an upper bound on data mining;
  - they were 58% lower after publication.
- **Efficiency moves with the ecology.** Lo's Adaptive Markets Hypothesis
  ([2004](https://www.mit.edu/~alo/Papers/JPM2004.pdf)) ties the degree of efficiency to the number of competitors, the
  size of the opportunity and the adaptability of participants. An edge's life is therefore a question about who
  enters, not about the calendar.
- **In the lab:**
  - The carry's thin-coin part decays, with a half-life of about 5-6 months in 2026 (R883, R923; allocator v4's
    mixture).
  - Its liquid part shows no measurable decay over 2024-2026 (R920: half-life 43 months, CI 10.6 to infinity), but pays
    below cash.
  - The crypto variance premium has shrunk (R411).
  - The One Trading and Bitstamp gaps closed within a quarter (R566).
- **Three handles, used together:**
  1. **Watch the cause.** Does the payer still pay? Does the constraint still hold? Is a large competitor arriving?
     Has the venue changed its rule? Kraken's 2026-06-02 formula change (R920, R923) is the kind of event to catch on
     the day it happens. The Monday radar watches announcements and listings.
  2. **Use the base rate of decay for the type.** Visible, high-capacity edges decay fastest; small, inconvenient ones
     last longest.
  3. **Raise a live alarm.** Compare live results with what the edge's own model predicts, and exit on a change point
     (M1200, Adams-MacKay, tested in R630). Size as if it will decay (allocator v4's decay mixture).
- **The useful "dynamic" is:**
  - a fixed rule that rests on a named cause;
  - a kill rule tied to that cause;
  - sizing that expects decay.

  Hourly re-fitting is not it. The lab's re-learning rules did not beat fixed ones net of costs: DYN1, R233, R600,
  R810.

## 4. Assumptions to question
1. **"CARRY_KHL is a Kraken segmentation gap."** It is also a premium paid by levered small traders, against scarce
   arbitrage capital, and it predicts crashes (BIS above). What to do:
   - state the carry's kill rule in terms of its causes: Kraken's leverage demand (open interest, positioning, R926's
     z gauge), the arbitrage capital on its coins (new EU venues, OKX and Bitstamp listings), and Kraken's formula;
   - add the stress tail of a levered-side crash.
2. **"Waiting is not paid."** That holds where natural buyers are many (stETH). It may fail in thin LRT pools, which
   are small and need patience: our niche. M1220 and K37 stay open, and need a live executable exit pool. RADAR2's
   redeemable alarm returns NO_MARKET for ezETH and rsETH, because their Balancer V2 pools are empty.
3. **"Insurance selling is a durable premium."** In crypto it is shrinking fast (R411), and institutions with large
   capacity sell it. It is not our niche. No new lane.
4. **"Faster is better."** For us, slower is better. No new sub-daily strategy. Execution work targets the entries of
   slow strategies (R513/R514 on Kraken, R892 on Hyperliquid).
5. **"Beating the Livret A is enough."** The Livret A is the riskless bar. A risky strategy should also be shown
   against a simple risky holding with a long record, for example a world-equity index fund, and against buy-and-hold
   BTC/ETH sized to the same volatility. This is a benchmark row, information only, not advice. It is to be added to
   the allocator report when it is next rerun.
6. **"More tests, more chances."** The program has about 9.8 million trials (`registry.program_trials()`). Harvey, Liu
   and Zhu (2016, *Rev. Financial Studies* 29(1), not re-read here) argue for t above 3 on new factors. The lab's
   decided experiments pass 15% of the time (MENDELEEV2). So:
   - fewer tests, each with a strong first-principles card (section 5);
   - forward reads remain the only decisive evidence.

## 5. The card every new idea fills before a unit is launched
1. Which of the five sources? Who pays, and why do they keep paying?
2. Why do large players not take it: capacity, inconvenience, access, or patience?
3. What would kill it, and which observable warns first?
4. How much of a 2k-50k EUR account can it hold, at what cost per trade, and for how long per position?
5. What is the worst case, and does it fit the owner's tail limit?

An idea that cannot answer questions 1-3 with something observable is not launched.

## 6. Reading list for the orchestrator (to read while units run)
- Pedersen (2015), *Efficiently Inefficient*: how each strategy's edge is a payment for a cost or risk.
- Ilmanen (2011), *Expected Returns*: the map of risk premia and their history.
- Lo (2017), *Adaptive Markets*: edges as an ecology.
- Schmeling, Schrimpf and Todorov, *Crypto Carry* (BIS WP 1087; *Management Science*).
- McLean and Pontiff (2016); Harvey, Liu and Zhu (2016); Berk and Green (2004); Shleifer and Vishny (1997).

## 7. What runs now, judged by the card
DYN2 (two units, started 2026-12-24) tests whether a better-executed weekly switch among the decoded strategies beats
a fixed trend ensemble. Its GMX v1 replication of R933's trader-informed detector is the only out-of-time test of that
detector before 2027.
- By the card, trend-style allocation is a weak candidate: it is high-capacity and widely known.
- So the expectation is low, and the next units will rank by card strength.
