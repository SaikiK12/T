# Quoting Kraken's thin perps near the world price, hedged on a deep venue (R865 FAIL)

## Résumé pour le propriétaire
- **La question.** Les tests de la journée (INDEXGAP R894, SHORTCON R895) disent que le « carry » Kraken-Hyperliquid
  est payé par des flux locaux. Ces flux poussent les petits perps de Kraken loin du prix mondial, dans les deux sens.
  On a donc testé l'autre façon de toucher la même prime. On pose chaque minute un ordre d'achat et un ordre de vente
  passifs sur Kraken, à k = 0,10 %, 0,20 % ou 0,40 % de part et d'autre du prix mondial (Binance). Chaque exécution
  est couverte aussitôt sur une place profonde (Hyperliquid), pour 1 000 $ par ordre.
- **Le résultat : non.** Sur 37 petites cryptos, 403 journées de 2026 et 3 200 à 9 600 exécutions simulées par
  réglage, on perd 25 à 33 points de base par exécution (0,25 % à 0,33 %) aux frais normaux. La perte va de 43 à 50
  points de base à frais doublés. Le test décisif demandait un gain ; il donne une perte, très nette (t de -14 à -32).
  Le verdict est FAIL.
- **Pourquoi.**
  - Environ la moitié des exécutions (à 0,10 %) arrivent quand le prix mondial vient de traverser votre ordre dans la
    minute. Quelqu'un plus rapide vous « ramasse ».
  - Pour le reste, Kraken reste décalé une heure plus tard. Fermer la position rend le décalage.
  - Sur les grosses cryptos (le témoin), on perd aussi, mais 10 à 12 points de base de moins. Les petits carnets sont
    pires, pas meilleurs.
- **Comparé au carry.** Sur les mêmes jours, le carry rapporte +5,4 points de base par jour et par euro engagé, avant
  ses coûts. La tenue de marché perd 31 à 105 points de base par jour et par euro engagé.
- **En une phrase.** Coter passivement les petits perps de Kraken en se couvrant ailleurs perd de l'argent. Avec un
  prix remis à jour chaque minute, les ordres se font ramasser dès que le marché mondial bouge. Ce n'est pas faisable
  sans robot, et même un robot qui recote chaque minute perd ici.
- **Ce que ça change pour vous.** Rien à faire. Le carry reste la seule forme mesurée de cette prime. Votre argent
  réel reste 100 % en liquidités tant que les vérifications propriétaire ne sont pas passées.

## Design (frozen: `experiments/x_thinmm_v1/PREREG.md`, sha256 b83e6cf2, commit 53e296be7)
- **Universe.** CARRY_KHL's 111 Kraken PF_ contracts, in terciles of the median daily Kraken perp volume over
  2026-01..09. The thin tercile has 37 coins under $54.8k a day; the liquid tercile has 37 coins at $372k a day or
  more. All 74 have a Binance USD-M listing.
- **Coin-days, seeded.**
  - Thin: CAPACITY's 5 days per coin plus 7 new days each, 444 coin-days on 214 distinct days.
  - Liquid: CAPACITY's 5 days per coin, 185 coin-days.
- **Tape and world mid.**
  - Tape: Kraken public executions (price, size, taker side).
  - World mid: the Binance USD-M 1m open in USD, using USDT/USD from Kraken spot, previous-day close.
- **Rule** (`lab/thinmm.py`).
  - Each minute, a bid at W(1 - k) and an ask at W(1 + k), q = $1,000, with |inventory| <= q.
  - A bid fills only on a taker-sell print strictly below it within the minute; asks fill symmetrically. The size is
    capped at the size printed beyond the quote.
  - A post-only no-cross filter voids a quote that an opposite print went through in the last 10 minutes.
  - Each fill is hedged at the next minute's world open, plus a 3 bp half-spread and the 0.045% Hyperliquid taker fee.
  - Kraken's maker fee is 0.02%, read live from the fee-schedule API, sha256 fb027e00.
  - FIFO netting. A lot left after 60 minutes is unwound on both legs as a taker: Kraken at the next closing-side
    print plus the 0.05% taker fee.
- **Tests.**
  - T1, decisive: thin coins, mean net per fill at 2x costs, day-clustered, Holm across k.
  - T2: net per capital-day against the carry.
  - T3: thin minus liquid.
  - 9 trials in total.
- **Power, computed before the freeze** from world 1m noise and the design only: MDE 3.6 to 14.4 bp per fill.

## Results (`experiments/x_thinmm_v1/results/summary.json`)

| k | thin fills | net/fill 1x | net/fill 2x | net/fill 3x | entry vs world | 30-min markout | liquid 2x | thin - liquid 2x |
|---|---|---|---|---|---|---|---|---|
| 10 bp | 9,639 | -33.2 (t -32.1) | -49.7 (t -44.1) | -66.1 | -11.2 | -13.0 | -37.4 | -12.3 (t -8.95) |
| 20 bp | 7,143 | -30.2 (t -21.4) | -47.5 (t -31.7) | -64.8 | -4.8 | -5.7 | -37.9 | -9.6 (t -5.03) |
| 40 bp | 3,164 | -24.9 (t -14.4) | -43.4 (t -23.6) | -61.9 | +3.9 | +7.8 | -32.9 | -10.5 (t -4.01) |

- **T2.** On 354 thin coin-days, the maker book at 1x earns -105.3, -75.5 and -30.7 bp per capital-day. CARRY_KHL earns
  +5.40 gross on the same coin-days. The differences have t of -16.5, -13.5 and -9.4.
- **Capacity.** On thin coins the book makes 7.9 to 23.9 fills a coin-day, or $2.3k to $6.0k of notional, against
  $46k printed. Net at 1x is -$5.8 to -$20.1 a coin-day.
- **Inventory risk.** The 5th-percentile fill loses about 95 to 107 bp. The worst fill loses 1,763 bp. A forced unwind
  waits a median 23 to 25 minutes for a closing print.
- **Decomposition** (post hoc, `results/posthoc.json`). At k = 10, 49% of thin fills come in minutes where the world
  moved against the quote by more than k. They lose 48.5 bp each. Fills with the world's move in our favour make
  -2.4 bp at k = 10 and +20.9 bp at k = 40 (t 6.55). These buckets condition on the hedge price, so they describe the
  loss and are not a rule.
- **Forced unwinds.** Their mean Kraken-world basis is -9.6 to -13.9 bp. The dislocation persists past an hour, and it
  is what the carry collects.

## Reading
- The brief's reading may still be right: local flow pushes Kraken's thin books away from world prices. But at a
  one-minute refresh the passive quoter is the one being picked off.
  - On fills, the world has moved through the stale quote (adverse selection, as in the micro family's R700-R702 and
    R701 nulls and R522).
  - On the rest, the persistent part of the gap is paid back at exit, because Kraken stays dislocated for over an hour.
- The carry and the per-fill harvest are not the same premium in two forms at this speed. The carry holds the
  persistent gap and is paid funding for it. The per-fill book pays fees and spread to enter and leave the same gap.
- R513's +4.91 bp passive entries are consistent with the "world with us" bucket. They do not survive the fills that
  come with world moves.
- What would be needed: requoting within the minute (a bot with sub-minute latency on both venues) and live books for
  queue position. The run-over bucket shows the size of the problem. R701 already found 0.2 to 0.5 bp left after 1 s
  against an 11 bp taker cost on the deep venues. Nothing here suggests a manual or minute-level version can work.

## Checks and limits
- **Kraken tape against Kraken 1m charts** (8 coin-days): volumes are identical, and the closes are equal in 82% to
  98% of minutes.
- **World mid against Kraken's index** (1h): median -14.3 bp on thin coins and -8.3 bp on liquid coins. This is the
  perp-below-spot basis, with |gap| above 100 bp in only 0.24% of hours. The identity guard dropped no coin-day.
- **Data not used for the verdict.** 41 thin coin-days had fewer than 5 prints. 38 capped liquid coin-days had less
  than 60 quote minutes.
- **No historical books.** Queue position and quote depth are unknown. On thin coins the no-cross filter cannot see
  every ask that a bid at W(1 - k) would cross.
- **Hedge price.** The hedge is priced at Binance's 1m open with Hyperliquid's costs.
- **Data folder.** `data/thinmm_20261223` (20 MB, provenance `docs/provenance/thinmm_20261223.json`) holds:
  - 259 new Kraken coin-days, none capped;
  - 629 Binance 1m daily files;
  - 8 Kraken 1m candle files;
  - 3 fee pages.
- **Code and tests.** `scripts/thinmm.py` and `scripts/x_thinmm_posthoc.py`; KATs in `tests/test_thinmm.py`
  (9 tests).
