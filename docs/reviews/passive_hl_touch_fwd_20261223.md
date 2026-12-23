# Passive entries at Hyperliquid's touch, every hour, on the carry's 39 coins: forward lane R892 (`passive_hl_touch_fwd`) frozen with a skew-calibrated decision bar (2026-12-23)

## Résumé pour le propriétaire
- **La question.** Quand le carry ouvre ou ferme une jambe sur Hyperliquid, il paie environ 7,6 pb (0,076 %) par
  jambe en prenant le marché tout de suite. Poser plutôt un ordre limite au meilleur prix et attendre 1 heure
  coûterait-il moins cher ? Le couloir R882 ne peut pas répondre : il n'a que quelques jambes par semaine.
- **Ce qui est fait.** Un enregistreur automatique (GitHub, gratuit, sans clé, aucun ordre) photographie chaque heure
  le carnet d'ordres d'Hyperliquid sur les 39 pièces du carry, des deux côtés (achat et vente), puis vérifie 1 heure
  et 6 heures plus tard si l'ordre limite aurait été exécuté. Les règles sont figées avant la première mesure
  (PREREG `e1071b09`). Aucune donnée en direct d'Hyperliquid n'a été lue aujourd'hui.
- **Le piège corrigé avant de commencer.** Les résultats d'une journée sont asymétriques : une exécution rapporte un
  petit gain fixe, un ordre manqué peut coûter beaucoup. Avec la règle habituelle (t ≥ 2), un « PASS » arriverait 14 à
  21 fois sur 100 même sans aucune économie. La barre est donc relevée à t ≥ 3,55, choisie par simulation pour que ce
  faux PASS reste sous 5 sur 100 (2,2 à 4,9 selon les hypothèses).
- **Ce que le test peut voir.** Une économie de 4 pb par jambe sera détectée 8 fois sur 10 en 90 jours (vers fin
  mars 2027). Une économie de 2 pb ou moins finira le plus souvent en FAIL. La borne théorique est d'environ 4,1 pb.
- **Ce que ça change pour vous.** Rien sur l'argent : tout reste en cash. Si le test passe, le carry pourrait
  économiser jusqu'à environ 4 pb par jambe sur Hyperliquid, un petit plus par rapport aux 0,6 à 2,5 pb par jour qu'il
  gagne au-dessus du cash. Ce n'est pas un gain à part entière.

## What was built
- `experiments/passive_hl_touch_fwd/PREREG.md`, frozen with `lab.prereg.freeze` (sha256 `e1071b09…`, commit
  `266f138bd`) before any snapshot exists; no live Hyperliquid call was made. Program trials 9,786,763 → 9,786,764.
- `experiments/passive_hl_touch_fwd/universe.csv`: the 39 coins R509 and R512 traded with a Hyperliquid leg (runs up
  to 2026-12-22; R512's 13 are a subset), with their Hyperliquid names from `experiments/xfund_eea_v1/symbols.csv`.
- `scripts/forward_passive_hl_touch.py`: the recorder. It reuses R882's frozen `scripts/forward_passive_hl.py`
  (the `l2Book` reader, the `candleSnapshot` parser, the fill and fallback rule `evaluate_one`, the fees) and R514's
  journal writer, all imported and not edited. New:
  - one snapshot per coin and UTC hour, both sides, in daily files (`journal/snapshots/<date>.csv`), so each hourly
    commit rewrites a file of at most about 200 KB;
  - evaluation of each side at H = 1 h and 6 h once H + 5 min have passed, one 5-minute and one 1-minute candle
    request per coin covering all its due snapshots, 1.5 s between candle requests;
  - a 3-day age limit (Hyperliquid keeps about 3.5 days of 1-minute candles);
  - the read: scored days, the sequential rule and the calibrated bar.
- `tests/test_forward_passive_hl_touch.py`: 6 known-answer tests on mocked `l2Book` and `candleSnapshot` responses.
  - The walk: $500.5 at 100.1, then $499.5 at 100.3, gives 19.98 bp against a mid of 100. The sell side, all at
    99.9, gives 10 bp.
  - A filled buy at 99.9 saves 19.98 + 4.5 + 8.5 = 32.98 bp. An unfilled sell after a 1% fall saves −100 bp. A coin
    with no print through its touch saves 0. A trade-through at 3 h fills at H = 6 h only.
  - A candle opening before the snapshot, or one without volume, never fills. Nothing is evaluated before H + 5 min,
    nothing twice, nothing past 3 days, and nothing when the candle request returns nothing.
  - The daily mean: buys 4..9 bp and sells −2 bp over 6 hours give 2.25 bp, fill rate 0.5, scored once final.
  - The sequential rule: RUNNING at 29 days, PASS at 30, FAIL at 30 on a zero mean, FAIL at 90 on a positive mean
    whose t never reaches 3.55, and a PASS after day 30.
  - The frozen constants match `power.json` (bar 3.55) and the fees R882's record (1.5 / 4.5 bp).
- `scripts/passive_hl_touch_power.py` → `experiments/passive_hl_touch_fwd/power.json` (27 s).
- `.github/workflows/kiro-hl-touch.yml`, the single writer of the journal:
  - cron `41 * * * *` and a manual dispatch;
  - pinned `checkout` and `setup-python` as in `checks.yml`;
  - `permissions: contents: write` only, concurrency group `kiro-hl-touch-single-writer`;
  - job timeout 10 minutes, script timeout 7 minutes;
  - it commits only `experiments/passive_hl_touch_fwd/journal/`, with five pull-rebase retries as
    `kiro-hl-passive.yml`, and prints no environment and no secret;
  - actionlint 1.7.7 clean.

## The rule
- **Passive order** at the snapshot's best bid (buy) or best ask (sell). **Filled** when a 5-minute trade candle
  with volume > 0, opening at or after t and closing by t + H, trades strictly through it. Cost: side × (limit /
  mid − 1) + 1.5 bp.
- **Otherwise a taker order at t + H**: side × (P_{t+H} / mid − 1) + the $1,000 walk + 4.5 bp, with P_{t+H} the
  open of the last 1-minute candle at or before t + H (then the last 5-minute close, then the mid).
- **saving** = walk + 4.5 bp − passive cost, per leg-side.
- **Decision** at H = 1 h on daily means (all coins, both sides, equal weight). A scored day has snapshots in at
  least 6 distinct hours and is final 4 days after it starts. On each scored day d = 30..90: PASS at the first d
  with mean > 0 and Newey-West t (lag 5) ≥ 3.55; FAIL at the first d with mean ≤ 0; FAIL at 90 without a PASS.
  NO_DECISION if neither by 2027-09-30.

## Power and the calibrated bar (`power.json`, seed 20261223)
- **Proxy.** HLPASSIVE's hourly panel on all 39 coins: every Kraken 1-hour trade candle with volume > 0,
  2026-01..09 (`data/deepbid_20261223/kraken_trade_1h`, pyarrow filter, no row from 2026-10-01), both sides;
  177,508 coin-hours over 273 days. No Hyperliquid row was read.

| Variant | Daily-mean SD | Skew | Fill rate | R514 rule false PASS | Bar 3.55 false PASS |
|---|---|---|---|---|---|
| touch 2 bp, 24 h, blocks of 1 | 6.8 bp | −0.80 | 67.6% | 13.8% | 2.8% |
| touch 2 bp, 24 h, blocks of 5 (primary) | 6.8 bp | −0.80 | 67.6% | 16.9% | 2.9% |
| touch 2 bp, 6 h, blocks of 1 | 9.9 bp | −1.72 | 67.6% | 17.8% | 4.2% |
| touch 2 bp, 6 h, blocks of 5 | 9.9 bp | −1.72 | 67.6% | 18.6% | 4.9% |
| touch 10 bp, 24 h, blocks of 1 | 6.9 bp | −0.88 | 63.2% | 14.2% | 2.2% |
| touch 10 bp, 24 h, blocks of 5 | 6.9 bp | −0.88 | 63.2% | 17.1% | 3.5% |
| touch 10 bp, 6 h, blocks of 1 | 10.0 bp | −1.30 | 63.2% | 14.6% | 3.5% |
| touch 10 bp, 6 h, blocks of 5 | 10.0 bp | −1.30 | 63.2% | 16.6% | 4.3% |

- **Why the bar moves.** The daily means are skewed to the left (fills add a small constant, misses subtract the
  drift), and the rule looks every day from 30 to 90. Both make a t ≥ 2.0 bar pass a zero saving far more often than
  its nominal 2.3%: 16.1-21.1% with this lane's sequential rule, 13.8-18.6% with R514/R882's rule (days 30-60). The
  bar 3.55 is the smallest on a 0.05 grid with at most 5% false PASS in all 8 variants.
- **P(PASS) by true mean saving δ, primary variant** (6-hour days in brackets):

| δ (bp per leg-side) | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| PASS by day 30 | 1.3% | 4.1% | 11.5% | 22.9% | 36.3% | 49.7% | 62.8% |
| PASS by day 90 | 2.9% (4.9%) | 11.9% (12.1%) | 32.2% (24.7%) | 57.7% (40.3%) | 80.2% (59.6%) | 92.2% (76.4%) | 97.7% (88.3%) |

- **MDE80 by day 90: 4.0 bp** (5.5 bp with 6-hour days); at a fixed 30 days, 7.75 bp (10.0).
- **The early FAIL costs power.** At δ = 2 bp the rule FAILs 68% of the time, mostly because some look between days
  30 and 90 sees a mean at or below 0. That is the briefed FAIL rule, kept as written.
- **Correction to HLPASSIVE's figures.** Its "MDE80 4.0 bp at 30 days, 2.5 at 90" used t ≥ 2.0 at a fixed 30 or 90
  days, which is anti-conservative on this series. Its run also used the 17 coins of its sampled ticket days
  (`experiments/passive_hl_fwd/power.json`, field `coins`), not the 39 its PREREG (lines 87 and 116) and review
  state. On 39 coins the daily SD is 6.8 bp against its 7.1; the conclusion that the hourly panel can decide holds,
  at 4.0 bp by day 90 rather than 2.5.
- **Martingale ceiling.** If prices were a martingale and the touch the only friction, E[saving] = P(fill) × (walk
  + taker − maker) ≈ 0.68 × 6.1 = 4.1 bp; adverse selection only lowers it. The lane can therefore confirm a saving
  near the ceiling, and will mostly FAIL a saving of 2 bp or less.
- **Calendar.** If the recorder starts on 2026-12-24 and every date is scored: day 30 is decidable from 2027-01-26,
  day 90 from 2027-03-27.

## Costs at 1x, 2x and 3x, and hurdles
| Cost multiplier | Taker cost of one HL leg-side | Martingale ceiling on the saving |
|---|---|---|
| 1x | 7.6 bp | 4.1 bp |
| 2x | 15.2 bp | 8.3 bp |
| 3x | 22.8 bp | 12.4 bp |

- The ceiling scales with the avoided cost (walk and fee difference times k). The FINDINGS will recompute the
  measured saving with the walk and both fees multiplied by 2 and 3.
- Against the cash hurdle (3-month T-bill about 1.13 bp/day) and the stake's bar (1.52 bp/day): a 4 bp saving on a
  leg-side is an increment to the carry's net, not an edge of its own. The campaign's estimate for this lever is
  about +0.4 bp/day for the carry at 1x (R882's review); it is not measured here.

## Checks run
- `python -m unittest tests.test_forward_passive_hl_touch`: 6 tests OK (no network).
- `scripts/passive_hl_touch_power.py`: 27 s; output hashed in the PREREG; the vectorised Newey-West t equals
  `lab.stats.newey_west_t` at days 30 and 90 (asserted in the script).
- `actionlint` 1.7.7 on `.github/workflows/kiro-hl-touch.yml`: clean.
- The guards and the fast suite are in the branch's final commit message and `campaign/handoffs/HLTOUCH.md`.

## Not checked
- No live Hyperliquid call was made. The parsers are R882's, tested on mocks in Hyperliquid's documented format;
  the first scheduled run is the live test.
- How many hours a day GitHub delivers for an hourly cron; dates with fewer than 6 snapshot hours are not scored.
- Hyperliquid's request weights (2 per `l2Book`, 20 per `candleSnapshot`, 1,200 a minute) are recalled from its
  documentation, neither fetched nor measured.
- Whether all 39 coins are still listed on Hyperliquid; an empty book is skipped and logged.
- Our own order's queue position (the trade-through fill avoids assuming one). The proxy is Kraken's tape.

## Registry
- R892 RUNNING / PENDING, 1 trial.
- M1184 REGISTERED (rid R892, was UNTESTED); M1112 (the calibrated sequential bar) and M1113 (the per-coin touch
  map, reported) REGISTERED; M1114 unused.
- Forecasts F356-F359, written before the first snapshot (`PREREG.md` lines 123-126).
- `registry/lane_families.csv`: `passive_hl_touch_fwd,carry`.
