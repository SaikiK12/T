# dYdX governance wind-downs: does the mid converge to the oracle by rule? (R876, 2026-12-23)

## Résumé pour le propriétaire
- **La question.** Quand dYdX ferme un marché par vote, toutes les positions sont soldées au prix de l'oracle à une
  heure connue. Si le carnet affiche un prix différent avant, acheter sous l'oracle (ou vendre au-dessus) et attendre
  le règlement rapporte l'écart, couvert sur Binance.
- **Ce qu'on a mesuré.** 30 votes passés (juin 2024 à septembre 2026), 197 marchés avec données, toutes avant le
  2026-10-01. La règle est confirmée : l'oracle reste figé après le règlement dans 98,5 % des marchés.
- **Le résultat.** Les écarts existent mais viennent de carnets morts : 190 marchés sur 194 n'échangeaient rien dans
  la semaine normale avant le vote. La règle d'entrée gelée ne trouve que 10 transactions à coûts doublés (7 jours
  distincts) : +643 points de base en moyenne, mais t = 1,16, une seule transaction (NMR) fait l'essentiel, et la
  règle gelée classe le test INCONCLUSIF (moins de 10 jours).
- **Ce que ça change pour vous.** Rien : la mise possible est d'environ **39 USD par marché** (médiane), 1 entrée sur
  10 accepte 2 000 EUR, aucune n'accepte 50 000 EUR. Le funding n'est pas extrême pendant le vote (NULL).
- **Phrase simple.** Les fermetures de marchés dYdX laissent des prix affichés faux, mais personne ne vend vraiment
  à ces prix : il n'y a rien à gagner avec 2 000 à 50 000 EUR.

## Technical body
Lane `experiments/x_winddown_v1` (PREREG `4535a107`, frozen in 9331eda80 after counts-only power and before any gap
statistic), runner `scripts/winddown.py`, formulas `lab/winddown.py` (KATs in `tests/test_x_winddown.py`), data
`data/wind_down_20261223` (provenance `docs/provenance/wind_down_20261223.json`). Method rows M1245 (updated),
M1224-M1226. Full numbers in `experiments/x_winddown_v1/FINDINGS.md`.

### Mechanism and sample
A passed proposal executes `MsgUpdateClobPair` to `STATUS_FINAL_SETTLEMENT` and disables the market-map oracle at the
vote's end; positions close at the frozen oracle. Events: PASSED proposals with at least one such message and voting end
before 2026-10-01: 30 proposals, 203 (proposal, market) rows. CHANGELOG counted 24 proposals and 186 markets from titles;
the message-based count adds 2024-06..2025-01 proposals (61, 147, 177, 197, 202, 205) and drops 198 (no ticker named).
dYdX has no denylist row.

### Results
- **T1:** per-market mean gap median +23.9 bp but p75 +2,473 and p90 +4,660 bp; the cross-market mean (+20.0 million bp,
  t 1.11) is set by three markets without normal-window candles. No time-to-settlement bucket is significant. Hourly
  AR(1) 0.97 (half-life 24 h): the gap is a stale quote, not a converging price.
- **T2:** 10 trades at 2x in 7 day clusters: mean net +643 bp (t 1.16), excess over cash +641 bp (t 1.16), median
  +178; 1x +608 (t 1.22), 3x +621 (t 1.12). Frozen verdict INCONCLUSIVE. The top trade (NMR-USD, +5,280 bp) had zero
  open interest. Hedge check: Binance close vs dYdX oracle at entry, median 11.5 bp.
- **T3:** funding W minus N -0.01 bp/h (t -0.74), absolute -0.03 (t -1.35): NULL.
- **Capacity:** stake cap median 39 USD (min of 10% of the hour's volume and 5% of open interest).

### What was not checked
- Executable depth: indexer candles carry the mid only, no spread or book. The entry rule only asks for one trade in
  the hour, so T2's numbers are an upper bound on what a taker could get.
- The settlement fee: the costs assume a taker fee on both sides (conservative if final settlement is free).
- One probe in this unit called `/v4/perpetualMarkets` live (field names); only MKR-USD's frozen 2025-09 entry was
  printed and the file was deleted, nothing from it is used.

### Radar spec (spec only, not built)
- **dYdX:** poll `https://dydx-rest.publicnode.com/cosmos/gov/v1/proposals?proposal_status=2` (voting period) every
  hour; flag any `MsgUpdateClobPair` with `STATUS_FINAL_SETTLEMENT`; for the named tickers, record
  `indexer.dydx.trade/v4/orderbooks/perpetualMarket/<TICKER>` hourly until the vote ends (best bid/ask, depth within
  50 and 200 bp of the oracle) and the oracle from `historicalFunding`. This supplies the missing executable-depth input;
  rerun T2 as a new lane on recorded books only.
- **Other venues with delist-at-reference rules (not read today; read and hash each rule before use):** Binance
  USD-M delistings, Hyperliquid delistings, OKX and Bybit delist notices, Kraken Futures contract retirements. For each:
  the announcement feed, the settlement reference the rule names, and the book of the delisted contract in its last
  72 hours. The `research/discovery/radar/` owners decide the poll; nothing places orders.
