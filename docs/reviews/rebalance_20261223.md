# Margin transfers between the Kraken and Hyperliquid accounts of the carry (REBALANCE, 2026-12-23)

## Résumé pour le propriétaire

- **De quoi il s'agit.** Le portage CARRY_KHL a deux comptes : un long sur Kraken, un short sur Hyperliquid. Quand le
  prix monte, Kraken gagne et Hyperliquid perd autant (et l'inverse quand il baisse). Le compte perdant s'approche
  de la liquidation si on ne lui renvoie pas de l'argent. TAILEVT disait « 2x seulement avec un transfert par jour »,
  sans compter le prix d'un transfert.
- **Un transfert coûte environ 1 $** (Kraken : 1 USDC de frais sur Arbitrum ou Base, minimum 4 USDC ; Hyperliquid :
  1 $ par retrait, environ 5 minutes ; gaz Arbitrum environ 0,003 $). Un transfert **par jour** coûte donc environ
  365 $ par an : à 2 000 €, c'est **4,2 à 4,4 points de base (pb) par jour, plus que tout le portage** (1,84 pb/jour
  à 1x). Le portage passerait alors sous le Livret A. Un transfert par semaine coûte 0,64 pb/jour à 2 000 €.
- **La bonne règle est une bande** (modèle de Miller et Orr, 1966) : on ne bouge l'argent que quand un compte a
  consommé 40 % de sa distance à la liquidation. Sur un panier de 20 grandes cryptos, de juin 2022 à septembre 2026
  (krach du 10 octobre 2025 compris) : **2,6 transferts par an à 1x, 5,9 à 1,5x, 8,9 à 2x, aucune liquidation**.
  Coût : 0,03 à 0,11 pb/jour à 2 000 €, moins de 0,03 pb/jour dès 10 000 €. Le transfert n'est plus un problème.
- **Sans aucun transfert** : 3 liquidations à 1x, 4 à 1,5x et 7 à 2x en 4,3 ans. Il faut donc surveiller.
- **Avec une seule crypto** (une paire au lieu d'un panier), même un transfert par jour ne protège pas : 0,06
  liquidation par paire et par an à 1x, 0,21 à 2x, à cause de sauts d'un seul jour (XRP le 13 juillet 2023, TRX le
  3 décembre 2024). C'est le panier qui protège, pas la fréquence des transferts.
- **Règle à suivre à la main (1x, 1,5x ou 2x, panier d'environ 20 cryptos)** :
  1. Au départ, mettre **47 % du capital sur Kraken et 53 % sur Hyperliquid**.
  2. **Une fois par jour**, regarder la valeur des deux comptes.
  3. Si Kraken tombe **sous 30 % du total**, ou Hyperliquid **sous 33 %** (34 % à 2x), envoyer des USDC du compte
     riche vers le compte pauvre pour revenir à 47 / 53. Cela fait environ 17 à 20 % du capital à chaque fois.
  4. Réseau : **USDC sur Arbitrum One** dans les deux sens (Base marche aussi depuis Kraken). Garder la marge Kraken
     en USDC : une perte non couverte par des dollars coûte 0,0025 % par heure (0,13 à 0,21 pb/jour si tout est en EUR,
     0,001 avec le coussin USDC de 30 % recommandé par EURBASE).
- **Ce qui reste face au Livret A** (0,68 pb/jour en équivalent avant impôt), après le coût de taille de CAPACITY et
  les transferts : à 2 000 €, +1,13 (1x), +2,00 (1,5x), +2,87 (2x) pb/jour ; à 50 000 €, +1,05 / +1,81 / +2,57.
  Ces chiffres supposent que le portage rapporte ce que prévoit l'allocateur : c'est une hypothèse, pas un fait.
- **À vérifier vous-même avant tout argent réel** : qu'un retrait Hyperliquid vers l'adresse de dépôt USDC Arbitrum
  de Kraken est bien crédité (essai avec 10 USDC) ; qu'un retrait Kraken vers l'adresse de dépôt Hyperliquid marche ;
  le frais Kraken pour changer des EUR en USDC ; que le taux de 0,0025 %/h est celui de votre compte européen. Rien ici ne
  passe d'ordre ni ne bouge d'argent.

## 1. Question, data and conventions

The carry holds N (USD) long on Kraken (EEA Futures, cross margin, maintenance 5%, class E level I,
`docs/archive/answers_20261124.md:8`) and N short on Hyperliquid (maintenance 1/(2 x maxLeverage), `lab.liquidation`).
A return r moves N r of equity between the accounts. TAILEVT (`docs/reviews/tail_evt_20261222.md:110-141`) counted
liquidations under daily and weekly transfers at no cost. This review prices the transfers, adds a latency, and
compares calendar, band and no-transfer policies.

- **Basket path** (the carry's 20 slots, R275 K20): the 20 coins with the longest Kraken daily mark history that
  Hyperliquid lists (ADA ATOM AVAX BCH BTC DOT ETH FIL LINK LTC SOL UNI XMR XRP OP APE NEAR DOGE TRX AAVE), equal
  weight, 2022-06-28..2026-09-30 (1,556 days; `data/tail_evt_20261222/kraken_mark_1d`, rows < 2026-10-01 filtered at
  read). Daily sd 3.41%; worst day 2025-10-10, basket mean mark low -28.7%. The basket excursion is the mean of the
  coins' excursions from the previous close, an upper bound. Hyperliquid maintenance of the basket 5.66% (HL meta
  2026-12-22).
- **Single pairs, hourly**: BTC and ETH, Binance 1h klines 2022-01..2026-09 (`data/klines_1h`), 4.75 years, the
  same price for both legs; HL maintenance 1.25% (BTC, 40x) and 2% (ETH, 25x).
- **Single coins, daily**: each basket coin alone, Kraken marks for both legs, 89 pair-years.
- **Second source** (`rebalance_20261223/second_source.csv`): the short leg's excursion uses Kraken's mark. Against
  Hyperliquid's own 1h candles (20 coins x 121 days, 2026-06..09) the mean daily excursion is 1.006x (up) and
  1.012x (down) Kraken's, median correlation 0.9997 / 0.9990. Kraken's BTC mark close against Binance's 00:00 UTC
  open: median gap 6.0 bp, 99th percentile 26 bp (1,653 days).
- Conventions (as `scripts/tail_evt_run.py`): the notional stays N (re-hedged each bar, its trading cost not charged
  and the same for every policy); a liquidated account loses all it holds at the liquidation price, the leg re-opens
  at the close for 0.175% of N, the book re-splits at once, and the notional is re-sized to the initial leverage on
  what is left. Funding flows per account are ignored.

## 2. Venue facts, read live 2026-12-23 (`rebalance_20261223/facts.json`: URL, UTC time, sha256)

| Item | Value | Source |
| --- | --- | --- |
| Kraken USDC withdrawal fee / minimum incl. fee | Arbitrum One 1 / 4 USDC; Base 1 / 2.5; Ethereum 0.41 / 0.49 (dynamic); Solana 0.60 / 0.72; Polygon 1 / 2 | Kraken support 360000767986, updated 2026-12-02 |
| Kraken USDC deposit credit time | Arbitrum One, Base, Ethereum ~20 min; Solana near-instant; Polygon ~25 min | Kraken support 203325283, updated 2026-12-10 |
| Kraken USDC deposit fee | USDC has no row on the deposit-fee page (free assumed: owner check) | Kraken support 360001388206 |
| Kraken uncovered-loss charge (Multi-M) | 0.0025%/h on non-USD-backed losses to 100k USD (0.0050% to 500k ... 0.0125%), effective 2026-02-26; avoided with USD, USDC, USDG or USDT collateral | Kraken support 4844392809620, updated 2026-11-16 |
| Kraken collateral conversion | "USDC, USDG, and USDT have 0% conversion fees" | same page |
| Kraken spot EUR -> USDC fee | not readable (page rendered by script): owner check | kraken.com/features/fee-schedule |
| Hyperliquid withdrawal | $1 fee, about 5 minutes; `withdraw3` takes any destination address | HL docs, exchange endpoint |
| Hyperliquid deposit | USDC on Arbitrum, Ethereum, Base or Polygon to the deposit address shown, "from a centralized exchange or another defi wallet"; no minimum on the page | HL docs, how to start trading |
| Hyperliquid USDC | natively minted (Circle CCTP); the legacy Arbitrum bridge holds < 10%; its old 5 USDC minimum is no longer on the page | HL docs, HyperCore USDC |
| Gas, 2026 median transaction | Arbitrum 0.0033 USD, Base 0.0014, Ethereum 0.016 | `data/gas_costs/gas.csv` |

The model charges 1 USD + 0.0033 USD of gas per transfer in either direction, no proportional cost (USDC at both
ends), the 4 USDC Kraken minimum, and fees at 1x, 2x and 3x. EURBASE's "typical 0.01%/h" from the Unified Wallet FAQ
was not re-read; the fees page above says 0.0025%/h for the first 100k USD.

## 3. Model (`lab/rebalance.py`, 10 known-answer tests in `tests/test_rebalance.py`)

- Account distances (`distance`, from `lab.liquidation.iso_liq_move`): Kraken long (e_K/N - mm_K)/(1 - mm_K),
  Hyperliquid short (e_H/N - mm_H)/(1 + mm_H). `centre_split` equalises them in closed form,
  e_K/N = ((1 - mm_K)(W/N - mm_H) + (1 + mm_H) mm_K) / (2 - mm_K + mm_H); it matches `lab.margin.split`'s bisection.
  Centre distance on the basket: 94.4% at 1x, 61.1% at 1.5x, 44.5% at 2x.
- Miller and Orr (1966, QJE 80(3), open copy): p. 423, eq. (10) cost per day gamma sigma^2 / (z Z) + v (Z + 2z)/3
  with Z = h - z; eq. (11) z* = (3 gamma sigma^2 / (4 v))^(1/3); eq. (13) h* = 3 z*; p. 424 "z* always lies at
  1/3 h*"; p. 425 sigma^2 = m^2 t, the variance of the daily change. `miller_orr` and `band_cost` reproduce it; the
  test finds the grid minimum within 1% of z* and h*, and a random walk gives E[T] = z(h - z)/sigma^2 and the mean
  balance (h + z)/3 within 5% and 3%. Baumol's sqrt(2bT/i) is `baumol` (formula only; no open copy read).
- Control bands (d, D, U, u), fixed plus proportional costs: Constantinides (1976), Harrison, Sellke and Taylor
  (1983), read only through Yamazaki (arXiv 1410.7490v4, p. 1); Eppen and Fama (1969) not read. Here the two
  triggers are the two accounts' distances: policy `band(s, rho)` checks once a day and, if either distance is below
  s times the centre distance, moves a fraction rho of the gap to the centre.
- **The mapping differs from Miller-Orr in one way.** The total equity is fixed and both accounts hold all of it, so
  a wider band has no interest cost; it costs liquidation risk. With a driftless walk and a return to the centre, the
  transfer rate is sigma^2 / D^2 for a trigger at distance D from the centre, so the fee cost falls as the band
  widens until the safety margin left for one day's jump is gone. The band is therefore chosen numerically: the
  cheapest band with no liquidation on the path and at most 0.05 model liquidations a year (block bootstrap, 200
  one-year paths, 10-day blocks, seed 20261223).
- Other tests: the hand case of one transfer (a -20% day at N = W = 100, fee 1 + 0.1%: 20 moved, cost 1.02, total
  98.98, both distances 0.4097), signs (a fall moves equity from Kraken to Hyperliquid), the liquidation threshold
  and loss, a latency of one bar that leaves the poor account exposed, the band trigger, and the uncovered-loss charge
  (0.0025%/h x 24 h x 20 = 0.012).

## 4. Basket results (`rebalance_20261223/policies_basket.csv`)

| L | Policy | Transfers/yr | Liquidations on path (long/short) | Closest call (long/short) | Model liq./yr |
| --- | --- | --- | --- | --- | --- |
| 1x | daily | 365 | 0 | 0.30 / 0.23 | 0 |
| 1x | weekly | 52 | 0 | 0.32 / 0.19 | 0 |
| 1x | none | 0.7 (forced) | 3 (1/2) | | 0.34 |
| 1x | band s 0.3 / 0.6 | 0.47 / 2.58 | 0 / 0 | 0.44 / 0.33 | 0 / 0 |
| 1.5x | none | 0.9 (forced) | 4 (1/3) | | 1.04 |
| 1.5x | band s 0.3 / 0.4 / 0.6 | 2.11 / 2.11 / 5.86 | 0 | 0.99 / 0.61 / 0.56 | 0.015 / 0 / 0 |
| 2x | daily | 365 | 0 | 0.64 / 0.49 | 0 |
| 2x | weekly | 52 | 0 | 0.86 / 0.47 | 0.015 |
| 2x | none | 1.6 (forced) | 7 (2/5) | | 2.16 |
| 2x | band s 0.3 / 0.4 / 0.5 / 0.6 / 0.7 | 3.3 / 4.7 / 6.6 / 8.9 / 17.4 | 0 | 0.88 / 0.85 / 0.73 / 0.76 / 0.65 | 0.25 / 0.13 / 0.005 / 0 / 0 |

"Closest call" is the largest share of an account's distance that one day's excursion used. Returning all the way
to the centre (rho = 1) needs fewer transfers than going half-way (rho = 0.5) at every s and leverage; their model
liquidation rates are within 0.05 a year of each other.

TAILEVT found weekly transfers unsafe at 2x (4 liquidations on its 101-coin basket). On these 20 large coins weekly
transfers had none (closest 0.86): the difference is the basket (alts with Hyperliquid maintenance up to 16.7%,
average 9.9% there against 5.7% here), the daily panel excursions TAILEVT used (trade prices on Kraken, deeper than
the mark), and its equal-margin split. Weekly
still costs 52 transfers a year where the band needs 9.

Choosing the band on the first half of the path alone (fewest transfers with no liquidation) picks s = 0.3 at every
leverage; on the second half it had no liquidation but used 0.99 of the distance at 1.5x
(`split_check.csv`). The bootstrap constraint is what moves the choice to s = 0.4-0.6. **The review's rule is
s = 0.6 at every leverage**, a margin of safety that costs at most 0.08 bp/day more than the cheapest feasible band.

## 5. Cost per stake and net excess over the French ladder (`per_stake.csv`, `best.csv`)

Fees in bp/day of the stake at 1x fees (3x fees in brackets), with the 4 USDC minimum. "Excess" = CAPACITY's carry net
of size-dependent trading cost (calibrated to R510, `docs/reviews/kraken_capacity_20261223/summary.json`; 1.5x
interpolated) minus transfer fees minus model liquidation loss minus EURBASE's ladder in pre-tax-equivalent bp/day
(0.679 to 25k EUR, 0.668 at 50k; `docs/reviews/eur_base_20261223.md:50,67`).

| Stake | L | Daily calendar: fee | Weekly: fee | Band s 0.6: transfers/yr, fee | Cheapest feasible band (fee) | Carry net | Excess, band s 0.6 | Excess, daily |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2,000 | 1x | 4.18 (12.5) | 0.64 | 2.6, 0.033 (0.099) | s 0.3 (0.006) | 1.84 | **+1.13** | -3.01 |
| 2,000 | 1.5x | 4.33 | 0.66 | 5.9, 0.075 (0.225) | s 0.4 (0.027) | 2.75 | **+2.00** | -2.26 |
| 2,000 | 2x | 4.41 (13.2) | 0.66 | 8.9, 0.114 (0.343) | s 0.5 (0.084, model liq. 0.005/yr) | 3.67 | **+2.87** | -1.42 |
| 10,000 | 1x / 1.5x / 2x | 0.91 / 0.92 / 0.92 | 0.13 | 0.007 / 0.015 / 0.023 | s 0.3 / 0.4 / 0.6 | 1.81 / 2.70 / 3.58 | +1.13 / +2.00 / +2.88 | +0.22 / +1.10 / +1.98 |
| 25,000 | 1x / 1.5x / 2x | 0.37 | 0.05 | 0.003 / 0.006 / 0.009 | s 0.3 / 0.4 / 0.6 | 1.78 / 2.61 / 3.45 | +1.10 / +1.93 / +2.76 | +0.73 / +1.56 / +2.39 |
| 50,000 | 1x / 1.5x / 2x | 0.19 | 0.03 | 0.001 / 0.003 / 0.005 | s 0.3 / 0.4 / 0.6 | 1.72 / 2.48 / 3.24 | +1.05 / +1.81 / +2.57 | +0.87 / +1.63 / +2.39 |

- With the band, transfers cost less than 0.12 bp/day at every stake and leverage at 1x fees (0.34 at 3x fees, 2k, 2x).
  The daily calendar costs 4.2-4.4 bp/day at 2,000 EUR and turns the excess negative; it is a 2k-10k problem only.
- The carry net column is the allocator's posterior as CAPACITY sized it, not a measured edge; the excess inherits
  its uncertainty (allocator posterior 1.69 +- 0.70 bp/day at 1x, `docs/reviews/allocator_20261222.md:12`).

## 6. Single pairs (`pairs_hourly.csv`, `coins_daily.csv`)

- **BTC hourly** (worst hour 2023-08-17 21:00 UTC, -11.1%): band s 0.5 checked daily, 0.84 / 1.90 / 3.37 transfers a
  year at 1x / 1.5x / 2x, no liquidation; no transfers: 1 / 4 / 6 liquidations in 4.75 years. Checking every hour
  instead of daily raises 2x to 4.6 transfers a year for no gain. A one-hour latency changes nothing on BTC.
- **ETH hourly** (worst hour 2025-02-03 02:00 UTC, -16.7%): band s 0.5 daily 1.90 / 4.00 / 6.32 a year, no
  liquidation; weekly calendar at 2x 1 liquidation; s 0.3 at 2x 1 liquidation; hourly checks with a one-hour latency
  at 2x 1 liquidation (closest 1.08); daily checks with a one-hour latency raise the 2x closest call from 0.65 to 0.88.
- **Each coin alone, daily** (89 pair-years): liquidations per pair-year 0.056 / 0.090 / 0.213 with daily transfers
  at 1x / 1.5x / 2x, 0.067 / 0.191 / 0.370 with band s 0.5, 0.067 / 0.269 / 1.009 weekly, 0.79 / 2.00 / 3.84 with none.
  At 1x with daily transfers the liquidations are one-day squeezes on the short side (XRP 2023-07-13, TRX
  2024-12-03, APE 2024-10-20 and 2026-04-24, FIL 2025-11-07): no transfer frequency removes them. A single-coin book is
  not safe at 1.5-2x whatever the transfer rule.

## 7. Latency and the EUR collateral (`eur_charge.csv`)

- Latency: about 25 minutes from Hyperliquid to Kraken (5 min withdrawal + about 20 min credit) and about 20 minutes
  from Kraken to Hyperliquid plus Kraken's processing. Against a once-a-day check it matters only on the most violent
  day: the one-hour tests above are the bound.
- Kraken charges 0.0025%/h on losses not backed by USD. With the band s 0.6 and an all-EUR Kraken account the charge is
  0.21 / 0.16 / 0.13 bp/day at 1x / 1.5x / 2x; with EURBASE's B2 split (30% of the Kraken account in USDC) it is
  0.001. Without transfers it is 0.10 (B2) to 0.55 bp/day (all EUR, 2x). Transfers in USDC cover the losses that
  trigger the charge.

## 8. Operating rule (for a broad basket of about 20 coins; by hand, once a day)

1. Split the stake **47% Kraken / 53% Hyperliquid** (the centre split at 1x, 1.5x and 2x with these maintenances).
2. Once a day at a fixed time, read both account values (equity, in USD).
3. **If Kraken is below 30% of the total, or Hyperliquid below 33% (34% at 2x), move USDC from the richer account
   to the poorer one until the split is back to 47 / 53.** These are the s = 0.6 triggers: a basket move of about
   -36% / +40% at 1x, -23% / +26% at 1.5x, -17% / +19% at 2x since the last transfer. Each transfer is about 17-20%
   of the stake.
4. **Hyperliquid to Kraken**: withdraw USDC from Hyperliquid (1 $ fee, about 5 minutes) to Arbitrum, then deposit
   on Kraken's USDC Arbitrum One address (about 20 minutes). **Kraken to Hyperliquid**: withdraw USDC on Arbitrum One
   (1 USDC fee, minimum 4) or Base (1 USDC, minimum 2.5) to the Hyperliquid deposit address. Keep the Kraken
   account's margin in USDC (or keep EURBASE's 30% USDC buffer).
5. Do not narrow the band to save fees: at s = 0.3 the 2x book had 0.25 model liquidations a year, and the saving is
   about 6 transfers, 6 USD, a year.

## 9. Allocator hook

`research/allocator/transfer_costs.json` (schema `transfer-costs/1`) gives, for each stake (2k, 10k, 25k, 50k EUR)
and leverage (1, 1.5, 2), `bp_day` = the fee cost of the s = 0.6 rule, with 2x and 3x fees, transfers a year,
liquidations on the path and in the model, and the cheapest feasible band beside it. ALLOCATOR2's
`lab/allocator.py` `transfer_cost_fn` reads `rows[].stake_eur`, `leverage` and `bp_day` (scaling as 1/stake below
2k). Liquidation losses are not in `bp_day`; at s = 0.6 the model gives none.

## 10. Limits and what was not checked

- The short leg's excursions on 2022-06..2026-05 are Kraken marks, not Hyperliquid's mark (checked against HL only
  on 2026-06..09); basis and funding between the accounts are ignored.
- The bootstrap uses one-year paths from the centre split and 10-day blocks; it does not see crashes longer than a
  block or regime persistence. The path and the model are the same data (in sample).
- The latency on daily bars is zero (a transfer counts before the next day's extreme); only BTC and ETH were tested
  with hourly bars and a one-hour latency.
- Not read in an open copy: Baumol (1952), Eppen and Fama (1969), Constantinides (1976), Harrison, Sellke and Taylor
  (1983; DTIC answered 403).
- Owner checks: (1) USDC on Arbitrum One for a French Kraken account (Kraken says some assets are not available in
  some countries); (2) a Hyperliquid withdrawal sent straight to a Kraken deposit address is credited (test with 10
  USDC); (3) a Kraken withdrawal to the Hyperliquid deposit address arrives, with its minimum; (4) the spot EUR/USDC
  fee; (5) which uncovered-loss rate applies to the EEA Unified Wallet (0.0025%/h fees page against 0.01%/h FAQ).
- No round id: an operations model that decides no edge. Nothing here places orders or touches keys.

Reproduce: `python scripts/rebalance_run.py` (about 35 s; writes `docs/reviews/rebalance_20261223/` and
`research/allocator/transfer_costs.json`); tests: `python -m unittest tests.test_rebalance`.
