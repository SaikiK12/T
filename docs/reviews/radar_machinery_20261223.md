# The weekly discovery machine: machinery changes, redeemable-asset discounts and dYdX wind-downs (RADAR2, 2026-12-23)

## Résumé pour le propriétaire
- **Pourquoi.** Chaque source de gain s'use : le gain net du carry réel est divisé par deux en six mois environ. Une
  nouvelle occasion naît souvent quand une règle du marché change. Trois unités ont écrit la méthode à la main
  aujourd'hui (le tableau des sources de gain, le registre de 50 changements de règles, l'alarme sur les décotes des
  jetons rachetables). Le radar du lundi la refait désormais tout seul, chaque semaine.
- **Ce que la machine surveille.** Les 43 adresses du registre des changements, les forums de gouvernance d'Aave, de
  Lido et de dYdX, les nouvelles plateformes DeFi de DefiLlama (603 suivies), ses 703 grands pools de rendement, les
  224 plateformes de dérivés de CoinGecko, les 195 perps de Kraken. Chaque page est relue, empreinte (sha256) et
  comparée à la semaine d'avant.
- **Comment une « piste » est signalée.** Il faut trois conditions à la fois. Le type de payeur (par exemple
  « protocole qui reverse des revenus », « prime pour attendre ») a réussi au moins 20 % des tests du labo. Aucune
  méthode du registre ne nomme encore l'élément. Vous pouvez atteindre les deux côtés (pas Binance, pas de KYC
  réservé aux institutionnels). Une piste n'est pas un résultat : c'est une idée à enregistrer, puis à tester avec
  un calcul de puissance d'abord.
- **Aujourd'hui (essai à blanc).** 1 piste sur 18 nouveaux éléments : Avant avkBTC, un produit de rendement sur la
  chaîne Ink, classé par mots-clés (à relire, probablement un faux positif). 43 sources relues, 1 refusée
  (airdrops.io, HTTP 403).
- **Décotes des jetons rachetables (M1218).** stETH s'achète 7,2 à 7,7 pb sous 1 ETH sur Curve, pour une attente
  annoncée de 23 jours chez Lido : 0,33 pb par jour d'attente, contre un seuil de 2,15. Pour déclencher, il faudrait
  une décote d'environ 49 pb. weETH : 8,8 pb pour 7 jours, soit 1,25 pb/jour contre un seuil de 3,37. Pas d'alarme.
  Les pools Balancer d'ezETH et de rsETH que WAITPRICE avait nommés sont vides : pas de prix exécutable pour ces
  deux jetons.
- **dYdX.** Aucun vote de fermeture de marché en cours aujourd'hui. Quand il y en aura, la liste des marchés visés
  apparaîtra dans le rapport du lundi, sans lecture de carnet d'ordres.
- **Ce que ça change pour vous.** Rien à faire. Chaque lundi, le rapport du radar se termine par une section
  « Nouvelles pistes de la semaine » avec ses sources. Aucun ordre, aucune clé, aucun argent réel.

## 1. What was built
- `scripts/radar_machinery.py`, mounted as `scripts/radar.py machinery` like `announce`, with three steps that each
  fail soft: `machinery`, `redeemable`, `winddown`. It writes `research/discovery/radar/machinery_state.json`,
  `machinery.json`, two new keys of `alarms.json` (`machinery`, `redeemable`) and the French section "Nouvelles pistes
  de la semaine" at the end of the day's report. `--out DIR` sends every output to another folder (dry run).
- The workflow [kiro-radar.yml](../../.github/workflows/kiro-radar.yml) gains two steps before the allocator: the
  edge-table view (`scripts/edge_table.py`, offline) and `radar.py machinery`. The commit step adds the three generated
  edge-table files. Pins and permissions are unchanged (`contents: write`, `actions: read`); actionlint 1.7.7 is clean.
- Reuse, not forks: CHANGELOG's source list and fetcher (`market_changelog.read_rows`, `get_source`, `sha256`,
  `TAXONOMY`), MENDELEEV's `edge_table.classify`, `locate` and `rates`, WAITPRICE's `lab.waitprice.entry_signal`,
  `capture_bp`, `predicted_wait_days` and `selector`, the radar's `guard` and `radar_announce.page_text`. The dYdX
  ticker rule repeats the ten lines of `scripts/winddown.py events()` because that runner belongs to a frozen lane.
- Known-answer tests: [tests/test_radar_machinery.py](../../tests/test_radar_machinery.py), 25 tests covering diffing,
  classification, the new-instance flag, d/W with units and signs, ABI encoding and decoding, malformed sources, the
  wind-down parser, and the `alarms.json` merge with `radar_caps()` unchanged.
- Folder documentation: [research/discovery/radar/README.md](../../research/discovery/radar/README.md), with a table of
  what each step reads and writes.

## 2. What the machine watches
| Source | Items (2026-12-23 dry run) | New this run | Kind of fact |
|---|---|---|---|
| CHANGELOG's URLs ([changelog_20261223.csv](../../research/discovery/changelog_20261223.csv)) | 43 distinct URLs, 42 hashed | baseline | static pages, announcement APIs, governance |
| DefiLlama `api.llama.fi/protocols`, watched categories, TVL >= 1 M USD | 603 | 2 (listed in the last 7 days) | protocol list |
| DefiLlama `yields.llama.fi/pools`, TVL >= 10 M USD (identity and TVL only) | 703 | baseline | pool list |
| CoinGecko `derivatives/exchanges/list` | 224 | baseline | venue list |
| Kraken Futures `instruments`, perps only | 195 | 0 | contract specs |
| Discourse `latest.json`: governance.aave.com, research.lido.fi, dydx.forum | 30 + 30 + 30 | 13 + 3 + 0 | governance topics |
| Ethereum eth_call at one block, Lido wait API, growthepie gas | 5 markets | – | executable quotes and rates |
| dYdX gov proposals in voting period | 0 | – | governance messages |

Each source fails soft and is listed under "Erreurs" in the section. A failed week keeps last week's hash and ids, so
it cannot produce a false "changed" or a false "new" the week after (tested). The first weekly run is the baseline for
undated lists; dated items (protocols, topics, perps) count when dated within the last 7 days.

## 3. How a flag becomes a registry candidate
1. **The flag.** An item is a new instance when (a) its payer row passes at least 20% of its decided rounds in
   `research/discovery/edge_rounds.csv`: today financing 15/55, design 5/23, segmentation 6/19, protocol cash flow 2/5
   and liquidity-for-time 1/3; (b) no `registry/methods.csv` row names it; (c) the owner reaches both sides. The
   section and `alarms.json` (`machinery.new_instances`) list each flag with its cell, the rule that set the cell, its
   source URL and sha256. Every other new item is listed with the reasons it was not flagged.
2. **Read by a unit, not by the bot.** A unit opens the source, checks the cell by hand (the rules are keywords) and
   runs `python -m lab find <name>` to catch a known mechanism under another name.
3. **Register.** If it is still new, the unit adds an UNTESTED row to `registry/methods.csv` from its own id block,
   with the radar run and the source's sha256 as provenance. MENDELEEV's table then counts it at the next weekly
   rebuild.
4. **Test.** Power comes first (`lab.power.mde` for the planned sample). Then a PREREG is frozen with
   `lab.prereg.freeze` before any outcome statistic, and the lane's series go into `denylist.csv` so the radar stops
   reading them. A candidate that cannot decide by its read date is a monitor, not a test.

The same path applies to a `redeemable` ALARM. It is a reason to look, and M1218's own spec still asks for three
hourly checks, executable depth and a forward ledger before anything counts (the first read is the M1220 test).

## 4. The redeemable-asset discount alarm today
Block 26,693,468 (ethereum-rpc.publicnode.com), ETH 1,506.20 USD (Chainlink). Cost 12.303 bp, of which 0.303 bp is
gas: growthepie's median Ethereum tx was 0.0303 USD on 2026-12-22, times 10 transactions over a 10,000 USD ticket.

| Asset | Market | q (tokens per ETH) | Rate | d (bp) | W (days) | d/W (bp/day) | Threshold | Level |
|---|---|---|---|---|---|---|---|---|
| stETH | Curve ETH/stETH | 1.000721 | 1 | +7.21 | 22.95 | 0.314 | 2.148 | OK |
| stETH | Curve stETH-ng | 1.000766 | 1 | +7.66 | 22.95 | 0.334 | 2.148 | OK |
| weETH | Curve weETH/WETH-ng | 0.900662 | 1.111266 | +8.75 | 7 | 1.250 | 3.369 | OK |
| ezETH | Balancer V2 ezETH/WETH | – | 1.092361 | – | 7 | – | – | NO_MARKET |
| rsETH | Balancer V2 rsETH/WETH | – | 1.087412 | – | 7 | – | – | NO_MARKET |

- Threshold = hurdle 0.679 x k 1.5 + cost / W - f + hazard 0.593 (frozen in `experiments/x_waitprice_v1/PREREG.md`
  T2). By hand for weETH: 1.0185 + 12.303 / 7 + 0.593 = 3.369. **f = 0**, because the PREREG's trailing Hyperliquid ETH
  funding is reserved (`denylist.csv`). With f = 0 the alarm fires only when the discount alone pays the Livret A
  hurdle. Positive funding would lower the bar one for one.
- The quote for the 10,000 USD ticket (6.6 ETH) was within 0.1 bp of the 1-ETH quote on all three Curve pools
  (d_ticket +7.21, +7.63 and +8.65 bp).
- W for stETH is Lido's own answer for a new request (`wq-api.lido.fi`, finalisation 22.95 days out). WAITPRICE's
  frozen model on validatorqueue gives 7.33 days, but that file's last row is 2026-10-25, 59 days old, so it is kept as
  a fallback only when its last row is at most 3 days old. The two disagree by a factor of 3.
- The Balancer V2 ezETH/WETH and rsETH/WETH pools are verified on-chain (`getPoolTokens` returns the right tokens) and
  hold under 0.05 of each token. Balancer's API (api-v3.balancer.fi) did not answer this host, Curve's lists show
  ezETH/WETH at 2 USD of TVL and rsETH pools under 1,000 USD, and WAITPRICE found Uniswap v3 too thin. These two
  assets have no executable exit quote on the pools named.

## 5. The dYdX wind-down watcher
It polls `cosmos/gov/v1/proposals?proposal_status=PROPOSAL_STATUS_VOTING_PERIOD` on dydx-rest.publicnode.com. It keeps
the proposals that move a clob pair to `STATUS_FINAL_SETTLEMENT`, or whose title says wind down or final settlement,
and lists the markets they name: market-map tickers, else `-USD` names in the title and summary. That is the rule of
WINDDOWN's `events()`. It records no book and no price. On 2026-12-23 no proposal was in its voting period.
WINDDOWN's hourly book recorder (its review, "Radar spec") is a separate forward lane, not built here.

## 6. What it cannot see
- **Weekly, not hourly.** A discount that opens and closes within a week is missed; M1218's spec asks for three
  hourly checks.
- **Rule-based cells.** MENDELEEV measured about 10% debatable rows. Today's one flag (Avant avkBTC, protocol x LSTs
  through the word "staked") is a likely misclass. Coverage by name misses a known mechanism under a new name, and a
  short ticker can over-match (an Aave topic on XUSD matched M1242's `*XUSD` symbols).
- **Noise on news pages.** Many CHANGELOG sources are news articles whose sidebars change. A changed page is reported,
  but every CHANGELOG row is covered or registered (M1241-M1245), so none can raise a flag.
- **No hidden venues.** It does not see sources outside its list: venues without a public list, Telegram or X
  announcements, private RFQ desks, or the Balancer V3, Uniswap v4 and Fluid pools where LRT liquidity may now sit.
- **Reach is a rule.** "Both sides" for DeFi is an assumption unless the text says KYC or permissioned. A new
  CoinGecko venue needs `yes` in venues.csv, so new venues are never flagged until a unit checks their terms.
- **Reserved series.** It reads nothing a frozen lane reserves (`radar.guard()` before every quote), so Hyperliquid
  funding cannot enter the alarm.

## 7. Checks run
- `python -m unittest tests.test_radar_machinery`: 25 OK. `tests.test_radar`, `test_radar_announce`,
  `test_forward_a_orderly_clamp` after the denylist comment row: 67 OK.
- Dry run from this host, 2026-12-23 13:44Z: `scripts/radar.py machinery --out <tmp>` covered 43 pages, 7 lists,
  5 markets and 0 dYdX proposals in under 2 minutes of wall time. The redeemable and dYdX steps took 2 s of it (log
  stamps 13:44:54 to 13:44:56). The edge-table rebuild went to a temporary folder and was byte-identical to the
  committed view. Both temporary folders were then deleted.
- `actionlint` 1.7.7 on `kiro-radar.yml`: clean.
- Not checked: a run on GitHub's runners (some hosts may refuse US runners, as Bybit does), and the second weekly run,
  the first with a previous state for pages and undated lists.
