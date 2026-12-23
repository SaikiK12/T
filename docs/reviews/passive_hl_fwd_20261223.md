# Passive entries on the Hyperliquid legs of the carry: forward lane R882 (`passive_hl_fwd`), frozen, and why it is a monitor (2026-12-23)

## Résumé pour le propriétaire
- **Ce qu'on mesure.** Quand le carry (R509, R512) ouvre ou ferme une jambe sur Hyperliquid, il paie aujourd'hui le
  prix du marché tout de suite : environ 7,6 pb (0,076 %) par jambe, dont 4,5 pb de frais. L'autre façon : poser un
  ordre limite au meilleur prix, attendre 1 heure, et ne prendre le marché que s'il n'est pas exécuté.
  L'« économie » est la différence de coût entre les deux.
- **Ce qui est fait.**
  - Un enregistreur automatique (GitHub, gratuit, sans clé, sans aucun ordre) photographie le carnet d'ordres
    d'Hyperliquid à chaque ticket du carry et juge le résultat 6 heures plus tard.
  - Les règles sont figées avant la première mesure (PREREG `37c2276c`). Aucune donnée en direct d'Hyperliquid n'a
    été lue aujourd'hui : la première vraie mesure sera le premier passage de l'enregistreur.
- **Ce que disent les calculs, avant de commencer.**
  - Les tickets avec une jambe Hyperliquid sont rares : 7 jours sur 32, environ 4 jambes ces jours-là. Les 30 jours
    de mesure exigés seront atteints vers mai 2027.
  - Même alors, le test ne pourra pas séparer une économie de 1 à 4 pb d'une économie nulle. Le plus petit effet
    qu'il détecte (34 pb) dépasse l'économie maximale possible (6 à 8 pb par jambe).
  - Un « PASS » arriverait environ 16 fois sur 100 même sans aucune économie réelle.
- **La borne théorique.** Si les prix évoluaient au hasard, l'économie moyenne serait au plus d'environ 4,1 pb par
  jambe (68 % d'ordres exécutés × 6,1 pb). Les mouvements défavorables après un ordre non exécuté la réduisent.
- **Ce que ça change pour vous.**
  - Rien sur l'argent : tout reste en cash.
  - L'estimation de la campagne pour ce levier est d'environ +0,4 pb par jour pour le carry. C'est peu à côté des 0,6
    à 2,5 pb par jour que le carry gagne au-dessus du cash. N'en tenez pas compte dans vos décisions.
  - Ce couloir sert de relevé : taux d'exécution, écarts et coûts réels sur les vraies jambes du carry.
  - Pour vraiment trancher, il faudrait mesurer toutes les pièces, des deux côtés, à chaque heure. Ce dispositif
    détecterait 4 pb en 30 jours. Il est proposé (M1184), pas lancé.

## What was built
- `experiments/passive_hl_fwd/PREREG.md`, frozen with `lab.prereg.freeze` (sha256 `37c2276c…`, commit `b4834600b`)
  before any snapshot exists. Program trials 9,786,737 → 9,786,738.
- `scripts/forward_passive_hl.py`: the recorder. It reuses R514's frozen `scripts/forward_passive_kraken.py` (the
  ticket reader, the journal writer and `read`, imported and not edited) and `lab.kraken` (`hl_book`, `side_fill`,
  `sides`). What is new:
  - the Hyperliquid side of each ticket;
  - the `candleSnapshot` reader;
  - Hyperliquid fees;
  - the taker fallback priced from 1-minute trade candles (Hyperliquid serves no mark-price candles), recorded in
    `px_src`;
  - a start date: tickets before 2026-12-23 would all be `late`, so they are not snapshotted;
  - no row written when the 5-minute candles are missing. A missing candle is not a zero saving.
- `tests/test_forward_passive_hl.py`: 4 known-answer tests on mocked `l2Book` and `candleSnapshot` responses. They
  cover the sides (enter, exit, inherit, drop, a ticket without a Hyperliquid leg), `late`, the $1,000 walk, fill and
  no-fill, the start cut and the signs:
  - the walk: $500.5 at 100.1, then $499.5 at 100.3, gives 19.98 bp against a mid of 100;
  - a filled buy at 99.9 saves 19.98 + 4.5 + 8.5 = 32.98 bp;
  - an unfilled sell after a 1% fall saves −100 bp.

  The tests also check that a candle opening before the snapshot, or one without volume, never fills, and the
  1-minute → 5-minute → mid fallbacks.
- `.github/workflows/kiro-hl-passive.yml`, the single writer of `experiments/passive_hl_fwd/journal/`:
  - pinned `checkout` and `setup-python` as in `checks.yml`;
  - `permissions: contents: write` only, concurrency group `kiro-hl-passive-single-writer`;
  - it commits only the journal, and prints no environment and no secret;
  - actionlint 1.7.7 clean.
- `scripts/passive_hl_power.py` → `experiments/passive_hl_fwd/power.json`: the power, computed before the freeze.
- `experiments/passive_hl_fwd/fees_page.json`: the Hyperliquid fee page, fetched twice (04:16:24Z and 04:24:29Z), with
  the same sha256 `b086a412…` both times. Perps tier 0: taker 0.045%, maker 0.015%.

## Timing: why the recorder runs on `workflow_run`
- The carry tick makes R509/R512's tickets at 01:17-01:20 UTC: the `run` column of their `tickets.csv` (2026-11-21 to
  12-20).
- It commits them at 01:20-01:28 UTC: the `Carry paper lanes` commits in the git log, 2026-12-06 to 12-23.
- GitHub starts this repository's crons 40-90 minutes late (`claude-clock.yml`, header).
- A snapshot more than 30 minutes after the ticket's run is `late` and is not decided on. So the brief's example cron
  alone (`47 0-7 * * *`) would have made nearly every snapshot `late`, and the lane could never decide.
- The workflow therefore runs when the carry tick completes (`workflow_run`). The cron and a manual dispatch remain as
  catch-up paths.
- Not checked: whether `workflow_run` fires after carry ticks dispatched by the clock with `GITHUB_TOKEN`. The share
  of `late` snapshots over the first ticket days will show it (forecast F418). If it does not fire, the fix is one
  dispatch line in the carry tick or the clock.

## Power before the freeze (`power.json`, seed 20261223)
- **Ticket flow.** Runs from 2026-11-21 to 2026-12-22 had Hyperliquid legs on 7 of 32 days, with 1-9 legs on those
  days (mean 3.9).
- **Calendar**, if every ticket day is on time:
  - 30 snapshot days: median 2027-05-07 (p10 2027-04-12, p90 2027-06-08);
  - 60 days: median 2027-09-22;
  - P(30 days by R509's look 2, 2027-05-18) = 0.69.
- **Dispersion proxy.** No Hyperliquid row was read. The proxy uses Kraken 1-hour trade candles of the same 39 coins,
  01:00 UTC hours of 2026-01..09, with a 2 bp touch:
  - fill rate within 1 h 68%;
  - SD 87 bp per leg-side, 70 bp per daily mean.
  - A 10 bp touch: 64% and 75 bp.

| True mean saving δ (bp/leg-side) | −4 | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|
| P(PASS) at 30 days | 9.1% | 15.9% | 17.7% | 19.6% | 21.4% | 23.2% |
| P(PASS) at 60 days | 5.2% | 11.3% | 14.0% | 15.0% | 19.4% | 20.7% |

- **The rule is anti-conservative on this series.** It passes a zero saving 15.9% of the time against a nominal
  2.3%. Fills add a small constant (walk + half-spread + 3 bp) and misses subtract the drift, so the daily means are
  skewed to the left. Thirty draws often contain no large miss, and the lag-5 Newey-West t is then too large.
- **The MDE at 80% power is 34 bp at 30 days and 28 at 60.** A leg-side saves at most about 6-8 bp: the walk +
  half-spread + 3 bp when filled, and about the half-spread when missed (an unfilled buy ended above its bid). The MDE
  is out of reach by construction.
- With a true +2 bp, the rule FAILs at 30 days 36% of the time.
- **Martingale benchmark.** If prices were a martingale and the touch were the only friction:
  - a filled leg would end, on average, at its limit;
  - so E[saving on misses] = −P(fill) × half-spread;
  - and E[saving] = P(fill) × (walk + taker − maker) = 0.68 × 6.1 = 4.1 bp.

  This is a ceiling for the read. Adverse selection on fills and misses only lowers it.
- **Reading.** R882 is a monitor for 1-4 bp. Its PASS or FAIL will not establish a saving of that size. Its value is
  the live record of fill rates at the touch, spreads, walks and miss drifts on the carry's own Hyperliquid legs.

## A design that could decide (M1184, not run)
- Every one of the 39 coins, both sides, every hour, on daily means (`panel_hourly` in `power.json`):
  - SD 7.1 bp per day;
  - MDE80 4.0 bp at 30 days and 2.5 bp at 90;
  - P(PASS | δ = 0) 7.8%.
- Once a day only (`panel`): MDE80 15 bp at 30 days.
- It needs an hourly Hyperliquid touch recorder (best bid and ask per coin per hour). The 5-minute candles of a day
  cost 39 requests. It would be a new lane with a new id.

## Costs at 1x, 2x and 3x, and hurdles
| Cost multiplier | Taker cost of one HL leg-side | Martingale ceiling on the saving | Campaign's lever estimate |
|---|---|---|---|
| 1x | 7.6 bp | 4.1 bp | about +0.4 bp/day |
| 2x | 15.2 bp | 8.3 bp | about +0.8 bp/day |
| 3x | 22.8 bp | 12.4 bp | about +1.2 bp/day |

- The ceiling scales with the avoided cost (walk and fee difference times k). The lever column scales the campaign
  state's +0.4 bp/day estimate by k; it is not measured here.
- Against the cash hurdle (3-month T-bill, about 1.13 bp/day) and the stake's bar (1.52 bp/day): even at 3x, the
  lever is an increment to the carry, not an edge of its own.

## Checks run
- `python -m unittest tests.test_forward_passive_hl tests.test_forward_passive_kraken`: 6 tests OK.
- `scripts/forward_passive_hl.py --read`: RUNNING, 0 days (offline; no journal yet).
- `scripts/passive_hl_power.py`: 37 s; output hashed in the PREREG.
- `actionlint` 1.7.7 on the workflow: clean.
- The guards and the fast suite are listed in the branch's final commit message and in
  `campaign/handoffs/HLPASSIVE.md`.

## Not checked
- No live Hyperliquid call was made: the parsers are tested on mocks in the documented format. The first scheduled
  run is the live test.
- Whether `workflow_run` fires after clock-dispatched ticks.
- Our order's queue position (the conservative trade-through fill avoids assuming one).
- Hyperliquid's 5,000-candle limit: the 1-minute candles last about 3.5 days, so an evaluation delayed beyond that
  falls back to 5-minute closes.

## Registry
- R882 RUNNING / PENDING, 1 trial.
- M1183 REGISTERED (rid R882); M1184 UNTESTED (the hourly panel); M1185 not used.
- Forecasts F414-F419, written before the first snapshot (`PREREG.md` lines 124-129).
- `registry/lane_families.csv`: `passive_hl_fwd,carry`.
